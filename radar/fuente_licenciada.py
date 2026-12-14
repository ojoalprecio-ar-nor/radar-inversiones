"""Fuente de datos con licencia comercial: Twelve Data (acciones y ETFs de EE.UU.).

Se usa en lugar de Yahoo Finance cuando existe el secret TWELVEDATA_API_KEY (ver proveedor.py).
El plan Venture de Twelve Data permite mostrar los datos en el sitio, la app y los emails,
siempre que se muestre "Data provided by Twelve Data" cerca de los datos.

Qué trae y qué no (frente a Yahoo):
- Sí: precios diarios (10 años), estadísticas (P/E, márgenes, deuda, etc.), dividendos, perfil,
  estados contables anuales.
- No (son de planes mucho más caros): precio objetivo y consenso de analistas, estimaciones de
  ganancias, composición de los ETFs, estados trimestrales. Esos bloques quedan vacíos.
- Acciones del Merval en pesos (.BA): no. BYMA pide un contrato propio; se saltean.

Costo en créditos (plan Venture: 610 por minuto, repartidos entre el radar y los precios): serie diaria 1, estadísticas 50, dividendos 20,
perfil 10, cada estado contable 100. Para no pasarse, los datos que cambian poco (estados,
dividendos, perfil) se renuevan por turnos: cada activo una vez cada N días hábiles.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import time
from collections import deque
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from analisis import dcf, dividendos, graham, num, rsi

TD = "https://api.twelvedata.com"
UA = {"User-Agent": "radar-inversiones/1.0"}
RAIZ = Path(__file__).resolve().parent.parent
FICHAS = RAIZ / "docs" / "fichas"

ATRIBUCION = {"nombre": "Twelve Data", "url": "https://twelvedata.com", "texto": "Data provided by Twelve Data"}


class LimiteCreditos:
    """Reparte las consultas para no pasar los créditos por minuto del plan."""

    def __init__(self, por_minuto: int):
        self.por_minuto = max(1, int(por_minuto))
        self.gastos: deque[tuple[float, int]] = deque()

    def esperar(self, costo: int):
        costo = min(costo, self.por_minuto)
        while True:
            ahora = time.monotonic()
            while self.gastos and ahora - self.gastos[0][0] >= 61:
                self.gastos.popleft()
            usados = sum(c for _, c in self.gastos)
            if usados + costo <= self.por_minuto:
                self.gastos.append((ahora, costo))
                return
            time.sleep(max(0.5, 61 - (ahora - self.gastos[0][0])))


_LIMITE: LimiteCreditos | None = None


def configurar(cfg: dict, cupo: str = "creditos_por_minuto"):
    """El plan Venture da 610 créditos por minuto para todo. El radar y los precios de la rueda corren
    a la vez un rato, así que cada uno tiene su cupo (config: creditos_por_minuto y creditos_precios_por_minuto)."""
    global _LIMITE
    f = cfg.get("fuente") or {}
    _LIMITE = LimiteCreditos(f.get(cupo, 480 if cupo == "creditos_por_minuto" else 120))


def clave() -> str:
    k = os.getenv("TWELVEDATA_API_KEY", "").strip()
    if not k:
        raise RuntimeError("falta el secret TWELVEDATA_API_KEY")
    return k


def _get(ruta: str, params: dict, costo: int, intentos: int = 3) -> dict:
    if _LIMITE is None:
        configurar({})
    ultimo = None
    for i in range(intentos):
        _LIMITE.esperar(costo)
        try:
            r = requests.get(f"{TD}/{ruta}", params={**params, "apikey": clave()}, headers=UA, timeout=60)
            if r.status_code == 429:
                time.sleep(30 * (i + 1))
                continue
            r.raise_for_status()
            j = r.json()
        except (requests.RequestException, ValueError) as e:
            ultimo = e
            time.sleep(5 * (i + 1))
            continue
        # Twelve Data devuelve errores con HTTP 200 y {"status": "error", "code": ...}
        if isinstance(j, dict) and j.get("status") == "error":
            if j.get("code") == 429:
                time.sleep(30 * (i + 1))
                continue
            raise RuntimeError(f"{ruta}: {j.get('message') or j.get('code')}")
        return j
    raise RuntimeError(f"{ruta}: {ultimo or 'demasiadas consultas'}")


def simbolo(tk: str) -> str:
    """Formato de Twelve Data: clases de acciones con punto (BRK-B -> BRK.B)."""
    return tk.upper().replace("-", ".")


def es_merval(tk: str) -> bool:
    return tk.upper().endswith(".BA")


def toca_hoy(tk: str, hoy: date, cada: int) -> bool:
    """Turno fijo por activo: cada `cada` días hábiles le toca renovar lo que cambia poco."""
    if cada <= 1:
        return True
    n = int(hashlib.md5(tk.encode()).hexdigest(), 16)
    return (hoy.toordinal() + n) % cada == 0


# ---------------------------------------------------------------- consultas

def serie_diaria(tk: str, años: int = 10) -> tuple[pd.Series, dict]:
    j = _get("time_series", {"symbol": simbolo(tk), "interval": "1day", "outputsize": min(5000, 252 * años + 30),
                             "order": "asc"}, 1)
    vals = j.get("values") or []
    if not vals:
        raise RuntimeError("sin historial de precios")
    s = pd.Series([num(v.get("close")) for v in vals], index=pd.to_datetime([v["datetime"] for v in vals]))
    return s.dropna().sort_index(), j.get("meta") or {}


def estadisticas(tk: str) -> dict:
    return _get("statistics", {"symbol": simbolo(tk)}, 50).get("statistics") or {}


def perfil(tk: str) -> dict:
    return _get("profile", {"symbol": simbolo(tk)}, 10)


def dividendos_td(tk: str) -> pd.Series:
    j = _get("dividends", {"symbol": simbolo(tk), "range": "full"}, 20)
    filas = [(d.get("ex_date") or d.get("payment_date"), num(d.get("amount"))) for d in (j.get("dividends") or [])]
    filas = [(f, v) for f, v in filas if f and v]
    if not filas:
        return pd.Series(dtype=float)
    s = pd.Series([v for _, v in filas], index=pd.to_datetime([f for f, _ in filas]))
    return s.groupby(level=0).sum().sort_index()


def estado(tk: str, ruta: str, clave_lista: str, n: int = 5) -> tuple[list[dict], dict]:
    j = _get(ruta, {"symbol": simbolo(tk), "period": "annual", "outputsize": n}, 100)
    return j.get(clave_lista) or [], j.get("meta") or {}


def cotizaciones(simbolos: list[str], tam: int = 100) -> dict[str, dict]:
    """Último precio y cambio del día de muchos símbolos (1 crédito por símbolo)."""
    out = {}
    for i in range(0, len(simbolos), tam):
        lote = simbolos[i:i + tam]
        j = _get("quote", {"symbol": ",".join(lote)}, len(lote))
        if len(lote) == 1 and "symbol" in j:
            j = {lote[0]: j}
        for s, q in (j or {}).items():
            if isinstance(q, dict) and q.get("status") != "error":
                out[s.upper()] = q
    return out


# ---------------------------------------------------------------- armado

def _g(d: dict, *ruta):
    for k in ruta:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d


def _suma(*vs):
    xs = [num(v) for v in vs if num(v) is not None]
    return sum(xs) if xs else None


def _fila_resultados(x: dict) -> dict:
    return {
        "ventas": x.get("sales"), "costo": x.get("cost_of_goods"), "bruta": x.get("gross_profit"),
        "id": _g(x, "operating_expense", "research_and_development"), "operativa": x.get("operating_income"),
        "ebitda": x.get("ebitda"), "intereses": _g(x, "non_operating_interest", "expense"),
        "antes_imp": x.get("pretax_income"), "impuestos": x.get("income_tax"), "neta": x.get("net_income"),
        "bpa": x.get("eps_diluted") if num(x.get("eps_diluted")) is not None else x.get("eps_basic"),
        "acciones": x.get("diluted_shares_outstanding") or x.get("basic_shares_outstanding"),
    }


def _fila_balance(x: dict) -> dict:
    ca, nca = _g(x, "assets", "current_assets") or {}, _g(x, "assets", "non_current_assets") or {}
    cl, ncl = _g(x, "liabilities", "current_liabilities") or {}, _g(x, "liabilities", "non_current_liabilities") or {}
    pn = x.get("shareholders_equity") or {}
    return {
        "activo": _g(x, "assets", "total_assets"), "activo_corr": ca.get("total_current_assets"),
        "caja": _suma(ca.get("cash_and_cash_equivalents"), ca.get("other_short_term_investments")),
        "inventario": ca.get("inventory"), "pasivo": _g(x, "liabilities", "total_liabilities"),
        "pasivo_corr": cl.get("total_current_liabilities"),
        "deuda": _suma(cl.get("short_term_debt"), ncl.get("long_term_debt")), "deuda_lp": ncl.get("long_term_debt"),
        "patrimonio": pn.get("total_shareholders_equity"),
        "intangibles": _suma(nca.get("goodwill"), nca.get("intangible_assets")),
        "resultados_acum": pn.get("retained_earnings"),
    }


def _fila_flujo(x: dict) -> dict:
    op, inv, fin = x.get("operating_activities") or {}, x.get("investing_activities") or {}, x.get("financing_activities") or {}
    fco, capex = op.get("operating_cash_flow"), inv.get("capital_expenditures")
    fcl = x.get("free_cash_flow")
    if num(fcl) is None and num(fco) is not None and num(capex) is not None:
        fcl = num(fco) + num(capex) if num(capex) < 0 else num(fco) - num(capex)
    return {
        "fco": fco, "capex": capex, "fcl": fcl, "dividendos": fin.get("common_dividends"),
        "recompras": fin.get("common_stock_repurchase"), "sbc": op.get("stock_based_compensation"),
        "emision_deuda": fin.get("long_term_debt_issuance"), "pago_deuda": fin.get("long_term_debt_payments"),
    }


def tabla(items: list[dict], fila) -> dict | None:
    """Lista de Twelve Data (más nuevo primero) -> {periodos, filas} como las fichas de siempre."""
    items = sorted([x for x in items if x.get("fiscal_date")], key=lambda x: x["fiscal_date"])
    if not items:
        return None
    filas: dict[str, list] = {}
    for x in items:
        for k, v in fila(x).items():
            filas.setdefault(k, []).append(None if num(v) is None else round(num(v), 4))
    filas = {k: v for k, v in filas.items() if any(e is not None for e in v)}
    if "bpa" not in filas and "neta" in filas and "acciones" in filas:
        filas["bpa"] = [round(n / a, 4) if n is not None and a else None for n, a in zip(filas["neta"], filas["acciones"])]
    return {"periodos": [x["fiscal_date"][:7] for x in items], "filas": filas} if filas else None


def _tipo(meta: dict, prf: dict, previo: dict | None) -> str:
    t = f"{meta.get('type') or ''} {prf.get('type') or ''}".lower()
    if "etf" in t or "fund" in t:
        return "ETF"
    if t.strip():
        return "EQUITY"
    return (previo or {}).get("tipo") or "EQUITY"


def _ficha_previa(tk: str) -> dict:
    try:
        return json.loads((FICHAS / f"{tk}.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def escala(st: dict) -> int:
    """Twelve Data no documenta si márgenes y rendimientos vienen en fracción (0,24) o en % (24).

    Un margen o un ROA mayor a 1,5 solo puede estar en %, así que se mira eso."""
    fi = st.get("financials") or {}
    xs = [num(fi.get(k)) for k in ("gross_margin", "operating_margin", "profit_margin", "return_on_assets_ttm")]
    return 100 if any(x is not None and abs(x) > 1.5 for x in xs) else 1


def _metricas(st: dict, prev_m: dict) -> dict:
    vm, fi = st.get("valuations_metrics") or {}, st.get("financials") or {}
    inc, bal, cf = fi.get("income_statement") or {}, fi.get("balance_sheet") or {}, fi.get("cash_flow") or {}
    ss, ps, dv = st.get("stock_statistics") or {}, st.get("stock_price_summary") or {}, st.get("dividends_and_splits") or {}

    def f(v, d=4):
        v = num(v)
        return None if v is None else round(v, d)

    esc = escala(st)

    def fr(v):  # porcentaje -> fracción, como guardan las fichas
        v = num(v)
        return None if v is None else round(v / esc, 4)

    ventas, bruta = num(inc.get("revenue_ttm")), num(inc.get("gross_profit_ttm"))
    rd = num(dv.get("trailing_annual_dividend_yield"))
    rd = rd / esc if rd is not None else None
    m = {
        "cap_mercado": f(vm.get("market_capitalization"), 0), "valor_empresa": f(vm.get("enterprise_value"), 0),
        "pe": f(vm.get("trailing_pe"), 2), "pe_futuro": f(vm.get("forward_pe"), 2), "peg": f(vm.get("peg_ratio"), 2),
        "p_ventas": f(vm.get("price_to_sales_ttm"), 2), "p_libro": f(vm.get("price_to_book_mrq"), 2),
        "ev_ebitda": f(vm.get("enterprise_to_ebitda"), 2), "ev_ventas": f(vm.get("enterprise_to_revenue"), 2),
        # El margen bruto de Twelve Data a veces viene en % y a veces en fracción: se calcula directo.
        "margen_bruto": f(bruta / ventas) if bruta is not None and ventas else None,
        "margen_operativo": fr(fi.get("operating_margin")), "margen_neto": fr(fi.get("profit_margin")),
        "roe": fr(fi.get("return_on_equity_ttm")), "roa": fr(fi.get("return_on_assets_ttm")),
        "deuda_patrimonio": f(num(bal.get("total_debt_to_equity_mrq")) / 100) if num(bal.get("total_debt_to_equity_mrq")) is not None else None,
        "liquidez": f(bal.get("current_ratio_mrq"), 2), "beta": f(ps.get("beta"), 2),
        "crec_ventas": fr(inc.get("quarterly_revenue_growth")), "crec_ganancias": fr(inc.get("quarterly_earnings_growth_yoy")),
        "fcl": f(cf.get("levered_free_cash_flow_ttm"), 0), "caja": f(bal.get("total_cash_mrq"), 0),
        "deuda": f(bal.get("total_debt_mrq"), 0), "ebitda": f(inc.get("ebitda"), 0), "ventas": f(ventas, 0),
        "acciones": f(ss.get("shares_outstanding"), 0), "payout": fr(dv.get("payout_ratio")),
        "rend_dividendo": f(rd * 100, 2) if rd is not None else None,  # en %, como en las fichas de siempre
        "short_pct": fr(ss.get("short_percent_of_shares_outstanding")), "insiders": fr(ss.get("percent_held_by_insiders")),
        "instituciones": fr(ss.get("percent_held_by_institutions")),
    }
    m = {k: v for k, v in m.items() if v is not None}
    if not m:
        return prev_m
    if m.get("fcl") and m.get("cap_mercado"):
        m["rend_fcl"] = round(m["fcl"] / m["cap_mercado"], 4)
    if m.get("deuda") is not None and m.get("ebitda"):
        m["deuda_neta_ebitda"] = round(((m["deuda"] or 0) - (m.get("caja") or 0)) / m["ebitda"], 2)
    return m


def crecimiento_historico(fc: dict):
    """Sin estimaciones de analistas, el crecimiento sale de la historia: BPA, o ventas si no hay BPA.

    Se limita entre 0 y 15 % por año, para no proyectar al futuro un salto puntual."""
    cr = fc.get("crecimiento") or {}
    for k, nombre in (("bpa", "histórico de la ganancia por acción"), ("ventas", "histórico de las ventas")):
        v = num(cr.get(k))
        if v is not None:
            return round(min(max(v * 100, 0), 15), 2), nombre
    return None, None


def leer_activo(tk: str, aaa: float, cfg: dict, hoy: date, previo: dict | None = None) -> dict:
    from ficha import _cagr, _serie_ratios, puntaje

    f_cfg = cfg.get("fuente") or {}
    cada = int(f_cfg.get("renovar_fundamentales_cada", 5))
    toca = toca_hoy(tk, hoy, cada)
    vieja = _ficha_previa(tk)
    if vieja.get("fuente") != "twelvedata":
        vieja = {}  # una ficha armada con Yahoo no se reutiliza: esos datos no se pueden mostrar

    closes, meta = serie_diaria(tk)
    precio = num(closes.iloc[-1])
    prf = {}
    if toca or not vieja.get("perfil"):
        try:
            prf = perfil(tk)
        except Exception as e:  # noqa: BLE001
            print(f"  {tk}: sin perfil ({e})")
    tipo = _tipo(meta, prf, previo)
    es_accion = tipo == "EQUITY"

    st = {}
    try:
        st = estadisticas(tk)
    except Exception as e:  # noqa: BLE001
        print(f"  {tk}: sin estadísticas ({e})")

    # Dividendos: se renuevan por turno; si no toca, se usan los guardados en la ficha.
    divs = None
    if toca or "dividendos" not in vieja:
        try:
            divs = dividendos_td(tk)
        except Exception as e:  # noqa: BLE001
            print(f"  {tk}: sin dividendos ({e})")
    if divs is None:
        guard = vieja.get("dividendos") or []
        divs = pd.Series([v for _, v in guard], index=pd.to_datetime([f for f, _ in guard])) if guard else pd.Series(dtype=float)
    hist = pd.DataFrame({"Close": closes})
    hist["Dividends"] = 0.0
    if not divs.empty:
        for f, v in divs.items():
            i = hist.index.searchsorted(f)
            if i < len(hist):
                hist.iloc[i, hist.columns.get_loc("Dividends")] += float(v)

    dv = st.get("dividends_and_splits") or {}
    eps = num(_g(st, "financials", "income_statement", "diluted_eps_ttm"))
    pr = (vieja.get("perfil") or {})
    a = {
        "tk": tk,
        "fuente": "twelvedata",
        "nombre": prf.get("name") or meta.get("name") or pr.get("nombre") or (previo or {}).get("nombre") or tk,
        "sector": prf.get("sector") or pr.get("sector"),
        "tipo": tipo,
        "moneda": meta.get("currency") or "USD",
        "precio": round(precio, 4) if precio else None,
        "fecha_precio": closes.index[-1].strftime("%Y-%m-%d"),
        "ch24": round((float(closes.iloc[-1]) / float(closes.iloc[-2]) - 1) * 100, 2) if len(closes) > 1 else None,
        "max52": round(float(closes.iloc[-252:].max()), 2),
        "min52": round(float(closes.iloc[-252:].min()), 2),
        "ma200": round(float(closes.iloc[-200:].mean()), 2) if len(closes) >= 200 else None,
        "rsi": rsi(closes.iloc[-300:]),
        "eps": eps,
        "pe": num(_g(st, "valuations_metrics", "trailing_pe")),
        "payout": round(num(dv.get("payout_ratio")) * 100 / escala(st), 1) if num(dv.get("payout_ratio")) is not None else None,
        # El plan Venture no trae precio objetivo ni consenso de analistas.
        "target": None, "consenso": None, "n_analistas": None,
    }
    a.update(dividendos(hist, precio, hoy))
    ex = dv.get("ex_dividend_date")
    if ex and str(ex) >= hoy.isoformat():
        a["prox_div"] = str(ex)[:10]

    # Ficha completa
    fc = {"tk": tk, "fuente": "twelvedata"}
    fc["perfil"] = {
        "nombre": prf.get("name") or pr.get("nombre") or a["nombre"], "sector": a["sector"],
        "industria": prf.get("industry") or pr.get("industria"), "pais": prf.get("country") or pr.get("pais"),
        "web": prf.get("website") or pr.get("web"), "empleados": prf.get("employees") or pr.get("empleados"),
        "descripcion": (prf.get("description") or pr.get("descripcion") or "")[:1500],
        "moneda_balance": pr.get("moneda_balance"), "bolsa": prf.get("exchange") or meta.get("exchange") or pr.get("bolsa"),
    }
    fc["metricas"] = _metricas(st, vieja.get("metricas") or {})
    fc["dividendos"] = [[f.strftime("%Y-%m-%d"), round(float(v), 6)] for f, v in divs.items()]

    if es_accion:
        anual = {}
        viejas = vieja.get("anual") or {}
        # Los estados contables (300 créditos) se renuevan solo en el turno de cada activo, también
        # la primera vez: así la primera corrida no tarda horas. Hasta su turno, la ficha va sin estados.
        if toca:
            for nombre, ruta, lista, fila in (("resultados", "income_statement", "income_statement", _fila_resultados),
                                              ("balance", "balance_sheet", "balance_sheet", _fila_balance),
                                              ("flujo", "cash_flow", "cash_flow", _fila_flujo)):
                try:
                    items, m_est = estado(tk, ruta, lista)
                    anual[nombre] = tabla(items, fila)
                    if m_est.get("currency"):
                        fc["perfil"]["moneda_balance"] = m_est["currency"]
                except Exception as e:  # noqa: BLE001
                    print(f"  {tk}: {ruta} ({e})")
                    anual[nombre] = viejas.get(nombre)
        else:
            anual = dict(viejas)
        fc["anual"] = {k: v for k, v in anual.items() if v}
        fc["ratios"] = _serie_ratios(anual.get("resultados"), anual.get("balance"), anual.get("flujo"))
        R = (anual.get("resultados") or {}).get("filas", {})
        F = (anual.get("flujo") or {}).get("filas", {})
        fc["crecimiento"] = {k: v for k, v in {
            "ventas": _cagr(R.get("ventas", [])), "bpa": _cagr(R.get("bpa", [])), "fcl": _cagr(F.get("fcl", [])),
            "dividendo": _cagr([d for _, d in (a.get("divs_anuales") or [])[-6:-1]]),
        }.items() if v is not None}
        fc["calidad"] = puntaje(fc)

    a["moneda_balance"] = fc["perfil"].get("moneda_balance")
    m = fc["metricas"]
    if es_accion and a["moneda_balance"] not in (None, "USD"):
        a["g"], a["graham"], a["dcf"] = None, None, None
    elif es_accion:
        g, g_fuente = crecimiento_historico(fc)
        a["g"], a["g_fuente"] = g, g_fuente
        a["graham"] = graham(a["eps"], g, aaa)
        a["dcf"] = dcf(m.get("fcl"), m.get("acciones"), g, cfg["tasa_descuento"], cfg["crecimiento_terminal"])
    else:
        a["g"] = a["graham"] = a["dcf"] = None

    mens = closes.resample("ME").last().dropna().iloc[-120:]
    a["serie"] = [[ix.strftime("%Y-%m"), round(float(v), 2)] for ix, v in mens.items()]
    a["resumen"] = {k: m.get(k) for k in ("cap_mercado", "pe_futuro", "roe", "margen_neto",
                                          "deuda_neta_ebitda", "crec_ventas", "beta") if m.get(k) is not None}
    if (fc.get("calidad") or {}).get("puntos") is not None:
        a["calidad"] = fc["calidad"]["puntos"]
    a["_ficha"] = fc
    return a


# ---------------------------------------------------------------- mercados y tasas

# Índices: mostrar el valor de un índice (S&P 500, Merval...) requiere licencia del dueño del índice.
# Se muestran los ETF que los siguen, que entran en el plan.
MERCADOS = [("SPY", "S&P 500 (SPY)"), ("QQQ", "Nasdaq 100 (QQQ)"), ("DIA", "Dow Jones (DIA)"), ("GLD", "Oro (GLD)"),
            ("ARGT", "Argentina (ARGT)"), ("EWW", "México (EWW)"), ("EWP", "España (EWP)"), ("EWZ", "Brasil (EWZ)"),
            ("ECH", "Chile (ECH)"), ("USD/MXN", "Dólar en pesos mexicanos"), ("USD/EUR", "Dólar en euros"),
            ("USD/BRL", "Dólar en reales"), ("USD/CLP", "Dólar en pesos chilenos"), ("USD/COP", "Dólar en pesos colombianos"),
            ("USD/PEN", "Dólar en soles")]


def mercados(cotiz: dict | None = None) -> list[dict]:
    out = []
    try:
        cotiz = cotiz if cotiz is not None else cotizaciones([s for s, _ in MERCADOS])
    except Exception as e:  # noqa: BLE001
        print("mercados:", e)
        return out
    for s, nom in MERCADOS:
        q = cotiz.get(s.upper())
        if not q:
            continue
        v, ch = num(q.get("close")), num(q.get("percent_change"))
        if v and v > 0:
            out.append({"tk": s, "nombre": nom, "valor": round(v, 4 if "/" in s else 2), "ch": round(ch, 2) if ch is not None else None})
    bono = bono_10_anios()
    if bono:
        out.insert(4, bono)
    return out


def _fred(serie: str) -> pd.Series | None:
    try:
        r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}", headers=UA, timeout=60)
        r.raise_for_status()
        df = pd.read_csv(io.StringIO(r.text))
        return pd.to_numeric(df.iloc[:, 1], errors="coerce").dropna()
    except Exception as e:  # noqa: BLE001
        print(f"FRED {serie}: no se pudo leer:", e)
        return None


def bono_10_anios() -> dict | None:
    """Tasa del bono del Tesoro de EE.UU. a 10 años (serie DGS10 de la Reserva Federal, dominio público)."""
    s = _fred("DGS10")
    if s is None or len(s) < 2:
        return None
    return {"tk": "DGS10", "nombre": "Bono 10 años EE.UU. (tasa %)", "valor": round(float(s.iloc[-1]), 2),
            "ch": round((float(s.iloc[-1]) / float(s.iloc[-2]) - 1) * 100, 2)}


def tasa_aaa(cfg: dict):
    """Reemplazo del bono AAA de Moody's (tiene derechos de autor): bono a 10 años + diferencia fija."""
    s = _fred("DGS10")
    if s is None or s.empty:
        return None
    v = float(s.iloc[-1]) + float((cfg.get("fuente") or {}).get("diferencia_aaa", 0.8))
    return round(v, 2) if 1 < v < 15 else None
