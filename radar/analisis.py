"""Cálculos del radar: indicadores, valor justo, semáforo y controles de calidad.

Todo acá es puro (no usa internet), así se puede probar con datos de ejemplo.
"""
from __future__ import annotations

import math
from datetime import date, timedelta

import pandas as pd


def num(v):
    """Devuelve un float válido o None (descarta NaN, infinitos y texto)."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def rsi(closes: pd.Series, n: int = 14):
    c = closes.dropna()
    if len(c) < n + 1:
        return None
    d = c.diff().dropna()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    if dn.iloc[-1] == 0:
        return 100.0
    rs = up.iloc[-1] / dn.iloc[-1]
    return round(float(100 - 100 / (1 + rs)), 1)


def dividendos(hist: pd.DataFrame, precio: float, hoy: date):
    """Rendimiento actual, promedio de 5 años, años seguidos de suba y posible recorte."""
    out = {"yield": None, "yield5": None, "anios_suba": None, "recorte": False,
           "div_ttm": None, "divs_anuales": [], "ultimo_div": None, "div_pagos": [], "div_frec": None}
    if "Dividends" not in hist or hist.empty:
        return out
    d = hist["Dividends"]
    d = d[d > 0]
    if d.empty:
        return out
    idx = d.index.tz_localize(None) if getattr(d.index, "tz", None) is not None else d.index
    d = pd.Series(d.values, index=idx)
    closes = hist["Close"]
    cidx = closes.index.tz_localize(None) if getattr(closes.index, "tz", None) is not None else closes.index
    closes = pd.Series(closes.values, index=cidx)

    desde = pd.Timestamp(hoy - timedelta(days=365))
    ttm = float(d[d.index > desde].sum())
    out["div_ttm"] = round(ttm, 4)
    out["ultimo_div"] = {"fecha": d.index[-1].strftime("%Y-%m-%d"), "monto": round(float(d.iloc[-1]), 4)}
    if precio and ttm:
        y = ttm / precio * 100
        out["yield"] = round(y, 2) if 0 < y < 25 else None

    anual = d.groupby(d.index.year).sum()
    completos = anual[anual.index < hoy.year]
    out["divs_anuales"] = [[int(a), round(float(v), 4)] for a, v in anual.items()][-11:]

    ys = []
    for a in list(completos.index)[-5:]:
        pc = closes[closes.index.year == a].mean()
        if pc and pc > 0:
            ys.append(completos[a] / pc * 100)
    if len(ys) >= 3:
        out["yield5"] = round(sum(ys) / len(ys), 2)

    seguidos = 0
    vals = list(completos.values)
    for i in range(len(vals) - 1, 0, -1):
        if vals[i] > vals[i - 1] * 1.001:
            seguidos += 1
        else:
            break
    out["anios_suba"] = seguidos if len(vals) >= 2 else None

    # Calendario: pagos (fecha de corte) de los últimos 12 meses, uno por mes.
    ult = d[d.index > pd.Timestamp(hoy - timedelta(days=372))]
    pagos = {}
    for f, v in ult.items():
        pagos[f.month] = {"mes": int(f.month), "monto": round(float(v), 4), "fecha": f.strftime("%Y-%m-%d")}
    out["div_pagos"] = sorted(pagos.values(), key=lambda x: x["mes"])
    n = len(pagos)
    out["div_frec"] = 12 if n >= 10 else 4 if n >= 3 else 2 if n == 2 else 1 if n == 1 else None

    # Posible recorte: el último pago es 10 % menor que la mediana de los 4 anteriores.
    if len(d) >= 5:
        previos = d.iloc[-5:-1].median()
        if previos > 0 and d.iloc[-1] < previos * 0.9:
            out["recorte"] = True
    return out


def graham(eps, g, aaa):
    """Fórmula revisada de Graham. g en %, ya acotado por crecimiento_conservador (máx. 10)."""
    eps, g, aaa = num(eps), num(g), num(aaa)
    if not eps or eps <= 0 or g is None or not aaa or aaa <= 0:
        return None
    g = min(max(g, 0), 10)
    return round(eps * (8.5 + 2 * g) * 4.4 / aaa, 2)


def dcf(fcf, acciones, g, tasa=9.0, terminal=2.5, anios=10):
    """Flujo de caja descontado en dos etapas: el crecimiento arranca en g y baja en línea recta
    hasta el perpetuo en `anios` años; después, valor terminal de Gordon."""
    fcf, acciones, g = num(fcf), num(acciones), num(g)
    if not fcf or fcf <= 0 or not acciones or acciones <= 0:
        return None
    g0 = min(max(g if g is not None else 3, 0), 10) / 100
    r, gt = tasa / 100, terminal / 100
    if r <= gt + 0.02:
        return None
    f = fcf / acciones
    total = 0.0
    for n in range(1, anios + 1):
        gn = g0 + (gt - g0) * (n - 1) / max(anios - 1, 1)
        f *= 1 + gn
        total += f / (1 + r) ** n
    total += f * (1 + gt) / (r - gt) / (1 + r) ** anios
    return round(total, 2)


FINANCIERAS = ("bank", "insurance", "capital markets", "mortgage", "financial conglomerates")


def es_financiera(fc: dict | None) -> bool:
    ind = ((fc or {}).get("perfil") or {}).get("industria") or ""
    return any(k in ind.lower() for k in FINANCIERAS)


def crecimiento_conservador(fc: dict | None, g_yahoo=None):
    """Crecimiento anual de ganancias en %, para valuar. Usa el promedio de las estimaciones de este año
    y del próximo (nunca un solo año extraordinario), con tope de 10 % y piso de 0 %."""
    est = ((fc or {}).get("estimaciones") or {}).get("bpa") or {}
    cs = [num((est.get(k) or {}).get("crec")) for k in ("0y", "+1y")]
    cs = [c for c in cs if c is not None]
    if cs:
        g, fuente = sum(cs) / len(cs) * 100, "estimaciones de este año y el próximo"
    elif num(g_yahoo) is not None:
        g, fuente = num(g_yahoo), "último año"
    else:
        return None, None
    hist = num(((fc or {}).get("crecimiento") or {}).get("bpa"))
    if hist is not None:  # promedia con el crecimiento real de los últimos años
        g, fuente = (g + hist * 100) / 2, fuente + " y crecimiento real reciente"
    return round(min(max(g, 0), 10), 2), fuente


def _anuales(fc, seccion, fila):
    t = ((fc or {}).get("anual") or {}).get(seccion) or {}
    return t.get("periodos") or [], (t.get("filas") or {}).get(fila) or []


def _precio_promedio_anio(serie, periodo):
    """Promedio de los 12 cierres mensuales que terminan en el cierre del ejercicio."""
    meses = [v for k, v in serie if k <= periodo][-12:]
    return sum(meses) / len(meses) if len(meses) >= 6 else None


def multiplo_historico(fc, fila_seccion, minimo, maximo, acotar=True):
    """Mediana del múltiplo precio / (dato por acción) de los ejercicios disponibles."""
    serie = (fc or {}).get("serie") or []
    seccion, fila = fila_seccion
    per, vals = _anuales(fc, seccion, fila)
    _, acc = _anuales(fc, "resultados", "acciones")
    out = []
    for i, p in enumerate(per):
        v = num(vals[i]) if i < len(vals) else None
        if fila != "bpa":  # dato total: se pasa a por acción
            a = num(acc[i]) if i < len(acc) else None
            v = v / a if v and a else None
        px = _precio_promedio_anio(serie, p)
        if v and v > 0 and px:
            m = px / v
            if not acotar or minimo / 2 < m < maximo * 2:
                out.append(m)
    if len(out) < 3:
        return None
    out.sort()
    med = out[len(out) // 2] if len(out) % 2 else (out[len(out) // 2 - 1] + out[len(out) // 2]) / 2
    return round(min(max(med, minimo), maximo), 2) if acotar else round(med, 4)


def fcl_normalizado(fc):
    """Flujo de caja libre promedio de los últimos 3 ejercicios (evita un año extraordinario).
    Si el flujo es menos de la mitad de la ganancia (inversión muy fuerte, como hoy en IA), el DCF
    no representa a la empresa y no se usa."""
    _, f = _anuales(fc, "flujo", "fcl")
    vals = [num(x) for x in f if num(x) is not None][-3:]
    if len(vals) < 2:
        return None
    prom = sum(vals) / len(vals)
    _, neta = _anuales(fc, "resultados", "neta")
    ns = [num(x) for x in neta if num(x) is not None][-3:]
    if ns and sum(ns) / len(ns) > 0 and prom < 0.5 * sum(ns) / len(ns):
        return None
    return prom


def valuar(a: dict, fc: dict | None, aaa, rf, cfg: dict) -> dict:
    """Calcula todos los métodos de valor por acción. No usa el objetivo de analistas."""
    for k in ("graham", "dcf", "per_hist", "pb_hist", "pe_hist", "pb_mult", "tasa_dcf", "g", "g_fuente"):
        a[k] = None
    a["metodo_valor"] = 2
    if a.get("tipo") != "EQUITY":
        return a
    if a.get("moneda") != "USD":
        return a  # precio en pesos (Merval): solo queda el método por dividendo
    m = (fc or {}).get("metricas") or {}
    extranjera = a.get("moneda_balance") not in (None, "USD")
    if extranjera:
        # ADR con balances en otra moneda: solo el PER histórico, que es un cociente y no depende de la moneda
        # (precio en US$ / ganancia en moneda local, por la ganancia del último ejercicio en la misma moneda).
        if a.get("moneda_balance") in ("ARS", "TRY", "VES"):
            return a  # monedas con inflación muy alta: el histórico no sirve
        # Sin acotar: el cociente mezcla monedas (y a veces varias acciones por ADR), así que no es un PER "normal".
        pe_h = multiplo_historico(fc, ("resultados", "bpa"), 8, 35, acotar=False)
        _, bpa = _anuales(fc, "resultados", "bpa")
        ult = num(bpa[-1]) if bpa else None
        tq = (((fc or {}).get("trimestral") or {}).get("resultados") or {}).get("filas", {}).get("bpa") or []
        tq = [num(x) for x in tq[-4:]]
        if len(tq) == 4 and all(x is not None for x in tq) and sum(tq) > 0:
            ult = sum(tq)  # ganancia de los últimos 12 meses (4 trimestres), en la misma moneda del balance
        p = num(a.get("precio"))
        if pe_h and ult and ult > 0 and p:
            v = pe_h * ult
            if p / 3 < v < p * 3:
                a["per_hist"] = round(v, 2)
        return a
    fin = es_financiera(fc)
    a["financiera"] = fin
    g, fuente = crecimiento_conservador(fc, (m.get("crec_ganancias") or 0) * 100 if m.get("crec_ganancias") is not None else None)
    a["g"], a["g_fuente"] = g, fuente
    est = ((fc or {}).get("estimaciones") or {}).get("bpa") or {}
    ests = [x for x in (num((est.get(k) or {}).get("prom")) for k in ("0y", "+1y")) if x and x > 0]
    eps_est = sum(ests) / len(ests) if ests else None  # ganancia esperada: promedio de este año y el próximo
    eps_t = num(a.get("eps"))
    # Ganancia normalizada: promedio entre la del último año y la esperada (evita años atípicos)
    eps_norm = (eps_t + eps_est) / 2 if eps_t and eps_est and eps_t > 0 else (eps_t if eps_t and eps_t > 0 else None)
    a["graham"] = graham(eps_norm, g, aaa)
    # PER histórico: ganancia esperada de este año × PER mediano propio de los últimos ejercicios
    pe_h = multiplo_historico(fc, ("resultados", "bpa"), 8, 35)
    eps_ref = eps_est or eps_t
    if pe_h and eps_ref and eps_ref > 0:
        a["pe_hist"], a["per_hist"] = pe_h, round(pe_h * eps_ref, 2)
    if fin:  # bancos y aseguradoras: precio / valor libro histórico
        pb = multiplo_historico(fc, ("balance", "patrimonio"), 0.6, 4)
        _, pat = _anuales(fc, "balance", "patrimonio")
        acc = num(m.get("acciones"))
        bv = num(pat[-1]) / acc if pat and num(pat[-1]) and acc else None
        if pb and bv and bv > 0:
            a["pb_mult"], a["pb_hist"] = pb, round(pb * bv, 2)
    else:
        beta = num(m.get("beta"))
        # Beta ajustada (Blume): 2/3 de la medida + 1/3 de 1, porque la beta tiende a volver a 1
        beta = 1.0 if beta is None else min(max(0.67 * beta + 0.33, 0.7), 1.6)
        tasa = min(max((rf or 4.2) + beta * cfg.get("prima_riesgo", 4.5), 7.0), 12.0)
        a["tasa_dcf"] = round(tasa, 2)
        a["dcf"] = dcf(fcl_normalizado(fc), m.get("acciones"), g, tasa, cfg["crecimiento_terminal"])
    return a


METODOS = ("per_hist", "graham", "dcf", "pb_hist", "dy_fair")
BONOS_ETF = {"SHY", "SGOV", "BIL", "BND", "AGG", "TLT", "IEF", "TIP", "LQD", "HYG", "EMB", "IEI", "GOVT", "VGSH"}


def evaluar(a: dict, reglas: dict) -> dict:
    """Valor justo = mediana de los métodos disponibles. Agrega margen, señales y estado."""
    # Valor por dividendo: el dividendo de hoy dividido por el rendimiento promedio de 5 años.
    a["dy_fair"] = None
    if (a.get("tipo") == "EQUITY" and a.get("div_ttm") and a.get("yield5") and a["yield5"] >= 1.5
            and not a.get("recorte") and (a.get("anios_suba") or 0) >= 1):
        a["dy_fair"] = round(a["div_ttm"] / (a["yield5"] / 100), 2)
    p = a.get("precio")
    vals = sorted(v for v in (a.get(k) for k in METODOS) if v and v > 0)
    a["metodos_n"] = len(vals)
    a["valor_incierto"] = False
    a["metodos_arriba"] = sum(1 for v in vals if p and v > p)
    if vals and p:
        # Mediana ponderada: el múltiplo histórico propio (PER, o precio/valor libro en financieras) cuenta doble
        doble = a.get("pb_hist") if a.get("financiera") else a.get("per_hist")
        pond = sorted(vals + ([doble] if doble else []))
        n = len(pond)
        med = pond[n // 2] if n % 2 else (pond[n // 2 - 1] + pond[n // 2]) / 2
        a["valor_justo"] = round(med, 2)
        # Incierto: menos de 2 métodos que den cerca (±35 %) del valor justo; los métodos no coinciden
        cerca = sum(1 for v in vals if abs(v / med - 1) <= 0.35)
        a["valor_incierto"] = cerca < 2
        a["metodos_cerca"] = cerca
    else:
        a["valor_justo"] = None
    a["margen"] = round((a["valor_justo"] - p) / a["valor_justo"] * 100, 1) if a["valor_justo"] and p else None
    a["valor_dudoso"] = False
    if a["margen"] is not None and a["margen"] > 60:
        # Una diferencia tan grande casi siempre es un error de datos: no se usa.
        a["valor_justo"], a["margen"], a["valor_dudoso"] = None, None, True
    a["potencial_analistas"] = round((a["target"] / p - 1) * 100, 1) if a.get("target") and p else None

    checks = []
    m = a["margen"]
    if m is not None:
        checks.append({"ok": m >= reglas["margen_min"],
                       "t": ("Cotiza en su valor justo" if abs(m) < 1 else f"Cotiza {m:.0f} % debajo de su valor justo" if m >= 0
                             else f"Cotiza {-m:.0f} % arriba de su valor justo") + (" (valor incierto)" if a["valor_incierto"] else "")})
    if a.get("rsi") is not None:
        r = a["rsi"]
        extra = ": sobrevendida" if r < 30 else ": sobrecomprada" if r > 70 else ""
        checks.append({"ok": r < reglas["rsi_compra"], "t": f"RSI {r:.0f}{extra}"})
    if a.get("yield") and a.get("yield5"):
        checks.append({"ok": a["yield"] > a["yield5"],
                       "t": f"Dividendo {a['yield']:.1f} % (promedio 5 años {a['yield5']:.1f} %)".replace(".", ",")})
    if a.get("ma200") and p:
        checks.append({"ok": p < a["ma200"],
                       "t": "Debajo de su promedio de 200 días" if p < a["ma200"] else "Arriba de su promedio de 200 días"})
    for c in checks:
        c["ok"] = bool(c["ok"])
    a["checks"] = checks
    a["puntos"] = sum(1 for c in checks if c["ok"])

    if a.get("tk") in BONOS_ETF:
        a["estado"] = "justa"  # ETFs de bonos: se miran por rendimiento y plazo (sección Bonos), no por señales
    elif not p or len(checks) < 2:
        a["estado"] = "sin_datos"
    elif a.get("recorte") and a.get("clase") == "div" and a.get("tipo") == "EQUITY":
        a["estado"] = "alerta"
    elif (m is not None and not a["valor_incierto"] and m < -reglas.get("margen_cara", 20) and a["metodos_n"] >= 2
          and a["metodos_arriba"] <= a["metodos_n"] - 2):  # al menos 2 métodos lo ven caro
        a["estado"] = "cara"
    elif _es_oportunidad(a, m, reglas):
        a["estado"] = "barata"
    else:
        a["estado"] = "justa"
    return a


def _es_oportunidad(a: dict, m, reglas: dict) -> bool:
    """Oportunidad: con valor justo, tiene que cotizar al menos margen_min % debajo y sumar otra señal.
    Sin valor justo (por ejemplo, ETFs), necesita min_condiciones_sin_valor señales (por defecto 3).
    Con exigir_margen en false vuelve la regla anterior: min_condiciones señales cualesquiera."""
    if not reglas.get("exigir_margen", True):
        return a["puntos"] >= reglas["min_condiciones"] and (m is None or m >= -10)
    if m is not None:
        # Además del margen, la mayoría de los métodos (y al menos 2) tienen que dar arriba del precio
        mayoria = a.get("metodos_n", 0) >= 2 and a.get("metodos_arriba", 0) >= max(2, a["metodos_n"] - 1)
        return (m >= reglas["margen_min"] and mayoria and not a.get("valor_incierto")
                and a["puntos"] >= reglas["min_condiciones"])
    return a["puntos"] >= reglas.get("min_condiciones_sin_valor", 3)


def control_calidad(nuevo: dict, previo: dict | None) -> list[str]:
    """Devuelve los problemas encontrados. Si hay alguno grave, se usa el dato anterior."""
    prob = []
    p = nuevo.get("precio")
    if not p or p <= 0:
        prob.append("sin precio")
    if previo and previo.get("precio") and p:
        cambio = abs(p / previo["precio"] - 1)
        if cambio > 0.5 and nuevo.get("tipo") != "CRYPTOCURRENCY":
            prob.append(f"el precio cambió {cambio:.0%} desde la última lectura")
    r = nuevo.get("rsi")
    if r is not None and not 0 <= r <= 100:
        prob.append("RSI fuera de rango")
    return prob
