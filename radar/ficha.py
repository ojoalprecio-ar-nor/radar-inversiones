"""Ficha completa de una empresa: perfil, estados contables, ratios, dividendos y estimaciones.

Cada ficha se guarda en docs/fichas/<TK>.json y la página la carga cuando abrís la empresa.
Todo es tolerante a fallas: si un bloque no se puede leer, queda vacío y el resto sigue.
"""
from __future__ import annotations

import math

from analisis import num

# Filas de yfinance que usamos (nombre en Yahoo -> clave corta)
RES = {
    "Total Revenue": "ventas", "Cost Of Revenue": "costo", "Gross Profit": "bruta",
    "Research And Development": "id", "Operating Income": "operativa", "EBITDA": "ebitda",
    "Interest Expense": "intereses", "Pretax Income": "antes_imp", "Tax Provision": "impuestos",
    "Net Income": "neta", "Net Income Common Stockholders": "neta2", "Diluted EPS": "bpa", "Basic EPS": "bpa2",
    "Diluted Average Shares": "acciones", "Basic Average Shares": "acciones2",
}
BAL = {
    "Total Assets": "activo", "Current Assets": "activo_corr",
    "Cash Cash Equivalents And Short Term Investments": "caja", "Cash And Cash Equivalents": "caja2",
    "Inventory": "inventario", "Total Liabilities Net Minority Interest": "pasivo",
    "Current Liabilities": "pasivo_corr", "Total Debt": "deuda", "Long Term Debt": "deuda_lp",
    "Stockholders Equity": "patrimonio", "Goodwill And Other Intangible Assets": "intangibles",
    "Retained Earnings": "resultados_acum",
}
FLU = {
    "Operating Cash Flow": "fco", "Capital Expenditure": "capex", "Free Cash Flow": "fcl",
    "Cash Dividends Paid": "dividendos", "Repurchase Of Capital Stock": "recompras",
    "Stock Based Compensation": "sbc", "Issuance Of Debt": "emision_deuda", "Repayment Of Debt": "pago_deuda",
}


def _f(v, d=4):
    v = num(v)
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return round(v, d)


def _tabla(df, mapa: dict, n: int):
    """DataFrame de yfinance (filas = cuentas, columnas = fechas) -> {periodos, filas}."""
    if df is None or getattr(df, "empty", True):
        return None
    cols = sorted(df.columns, reverse=True)[:n][::-1]  # más viejo a más nuevo
    out = {"periodos": [c.strftime("%Y-%m") for c in cols], "filas": {}}
    for nombre, k in mapa.items():
        if nombre in df.index:
            vals = [_f(df.loc[nombre, c], 4) for c in cols]
            if any(v is not None for v in vals):
                out["filas"][k] = vals
    for k in ("caja", "neta", "bpa", "acciones"):  # nombres alternativos de Yahoo
        alt = out["filas"].pop(k + "2", None)
        if alt and k not in out["filas"]:
            out["filas"][k] = alt
    f = out["filas"]
    if "bpa" not in f and "neta" in f and "acciones" in f:  # ganancia por acción calculada
        f["bpa"] = [round(n / a, 4) if n is not None and a else None for n, a in zip(f["neta"], f["acciones"])]
    return out if out["filas"] else None


def _div(a, b):
    return a / b if a is not None and b not in (None, 0) else None


def _serie_ratios(res, bal, flu):
    """Ratios por año calculados de los estados (márgenes, retornos, endeudamiento)."""
    if not res:
        return None
    per = res["periodos"]
    R = res["filas"]
    B = (bal or {}).get("filas", {})
    F = (flu or {}).get("filas", {})
    bper = (bal or {}).get("periodos", [])
    fper = (flu or {}).get("periodos", [])

    def col(fil, pers, k, p):
        if k not in fil or p not in pers:
            return None
        return fil[k][pers.index(p)]

    out = {k: [] for k in ("margen_bruto", "margen_operativo", "margen_neto", "roe", "roa", "roic",
                           "deuda_patrimonio", "liquidez", "cobertura_intereses", "conversion_fcl",
                           "payout_fcl", "crec_ventas", "crec_bpa")}
    for i, p in enumerate(per):
        g = lambda k: col(R, per, k, p)  # noqa: E731
        b = lambda k: col(B, bper, k, p)  # noqa: E731
        f = lambda k: col(F, fper, k, p)  # noqa: E731
        ventas, neta, oper = g("ventas"), g("neta"), g("operativa")
        out["margen_bruto"].append(_div(g("bruta"), ventas))
        out["margen_operativo"].append(_div(oper, ventas))
        out["margen_neto"].append(_div(neta, ventas))
        out["roe"].append(_div(neta, b("patrimonio")))
        out["roa"].append(_div(neta, b("activo")))
        tasa = _div(g("impuestos"), g("antes_imp"))
        tasa = min(max(tasa, 0), 0.4) if tasa is not None else 0.21
        capital = (b("deuda") or 0) + (b("patrimonio") or 0) - (b("caja") or 0)
        out["roic"].append(_div(oper * (1 - tasa), capital) if oper is not None and capital > 0 else None)
        out["deuda_patrimonio"].append(_div(b("deuda"), b("patrimonio")) if (b("patrimonio") or 0) > 0 else None)
        out["liquidez"].append(_div(b("activo_corr"), b("pasivo_corr")))
        it = g("intereses")
        out["cobertura_intereses"].append(_div(oper, abs(it)) if it else None)
        out["conversion_fcl"].append(_div(f("fcl"), neta) if (neta or 0) > 0 else None)
        dv = f("dividendos")
        out["payout_fcl"].append(_div(abs(dv), f("fcl")) if dv and (f("fcl") or 0) > 0 else None)
        if i:
            pv, pb = R.get("ventas", [None] * len(per))[i - 1], R.get("bpa", [None] * len(per))[i - 1]
            out["crec_ventas"].append(_div(ventas, pv) - 1 if ventas and pv and pv > 0 else None)
            bpa = g("bpa")
            out["crec_bpa"].append(_div(bpa, pb) - 1 if bpa is not None and pb and pb > 0 else None)
        else:
            out["crec_ventas"].append(None)
            out["crec_bpa"].append(None)
    out = {k: [_f(v) for v in vs] for k, vs in out.items() if any(v is not None for v in vs)}
    return {"periodos": per, "filas": out}


def _cagr(vals):
    xs = [v for v in vals if v is not None]
    if len(xs) < 2 or xs[0] <= 0 or xs[-1] <= 0:
        return None
    return _f((xs[-1] / xs[0]) ** (1 / (len(xs) - 1)) - 1)


def _estimaciones(t):
    est = {}
    try:
        ee = t.earnings_estimate
        if ee is not None and not ee.empty:
            est["bpa"] = {str(ix): {"prom": _f(r.get("avg")), "min": _f(r.get("low")), "max": _f(r.get("high")),
                                     "analistas": _f(r.get("numberOfAnalysts"), 0), "anio_ant": _f(r.get("yearAgoEps")),
                                     "crec": _f(r.get("growth"))} for ix, r in ee.iterrows()}
    except Exception as e:  # noqa: BLE001
        print("    earnings_estimate:", e)
    try:
        re_ = t.revenue_estimate
        if re_ is not None and not re_.empty:
            est["ventas"] = {str(ix): {"prom": _f(r.get("avg"), 0), "min": _f(r.get("low"), 0), "max": _f(r.get("high"), 0),
                                        "analistas": _f(r.get("numberOfAnalysts"), 0), "crec": _f(r.get("growth"))}
                             for ix, r in re_.iterrows()}
    except Exception as e:  # noqa: BLE001
        print("    revenue_estimate:", e)
    try:
        pt = t.analyst_price_targets
        if pt:
            est["objetivo"] = {k: _f(v, 2) for k, v in pt.items()}
    except Exception as e:  # noqa: BLE001
        print("    price_targets:", e)
    try:
        rc = t.recommendations
        if rc is not None and not rc.empty:
            est["recomendaciones"] = [{"periodo": str(r.get("period")), "compra_fuerte": int(r.get("strongBuy", 0)),
                                       "compra": int(r.get("buy", 0)), "mantener": int(r.get("hold", 0)),
                                       "venta": int(r.get("sell", 0)), "venta_fuerte": int(r.get("strongSell", 0))}
                                      for _, r in rc.iterrows()][:4]
    except Exception as e:  # noqa: BLE001
        print("    recomendaciones:", e)
    try:
        eh = t.earnings_history
        if eh is not None and not eh.empty:
            est["historial"] = [{"fecha": ix.strftime("%Y-%m") if hasattr(ix, "strftime") else str(ix),
                                 "estimado": _f(r.get("epsEstimate")), "real": _f(r.get("epsActual")),
                                 "sorpresa": _f(r.get("surprisePercent"))} for ix, r in eh.iterrows()][-8:]
    except Exception as e:  # noqa: BLE001
        print("    earnings_history:", e)
    return est or None


def ficha(t, info: dict, a: dict) -> dict:
    """Arma la ficha completa. `a` es el activo ya evaluado por _leer (precio, dividendos, etc.)."""
    es_accion = a.get("tipo") == "EQUITY"
    perfil = {
        "nombre": info.get("longName") or a.get("nombre"), "sector": info.get("sector"),
        "industria": info.get("industry"), "pais": info.get("country"), "web": info.get("website"),
        "empleados": info.get("fullTimeEmployees"), "descripcion": (info.get("longBusinessSummary") or "")[:1500],
        "moneda_balance": info.get("financialCurrency"), "bolsa": info.get("exchange"),
        "categoria": info.get("category"), "familia": info.get("fundFamily"),
        "gastos_fondo": _f(info.get("netExpenseRatio") or info.get("annualReportExpenseRatio")),
        "activos_fondo": _f(info.get("totalAssets"), 0),
    }
    m = {
        "cap_mercado": _f(info.get("marketCap"), 0), "valor_empresa": _f(info.get("enterpriseValue"), 0),
        "pe": _f(info.get("trailingPE"), 2), "pe_futuro": _f(info.get("forwardPE"), 2),
        "peg": _f(info.get("trailingPegRatio") or info.get("pegRatio"), 2),
        "p_ventas": _f(info.get("priceToSalesTrailing12Months"), 2), "p_libro": _f(info.get("priceToBook"), 2),
        "ev_ebitda": _f(info.get("enterpriseToEbitda"), 2), "ev_ventas": _f(info.get("enterpriseToRevenue"), 2),
        "margen_bruto": _f(info.get("grossMargins")), "margen_operativo": _f(info.get("operatingMargins")),
        "margen_neto": _f(info.get("profitMargins")), "roe": _f(info.get("returnOnEquity")),
        "roa": _f(info.get("returnOnAssets")), "deuda_patrimonio": _f(_div(num(info.get("debtToEquity")), 100)),
        "liquidez": _f(info.get("currentRatio"), 2), "prueba_acida": _f(info.get("quickRatio"), 2),
        "beta": _f(info.get("beta"), 2), "crec_ventas": _f(info.get("revenueGrowth")),
        "crec_ganancias": _f(info.get("earningsGrowth")), "fcl": _f(info.get("freeCashflow"), 0),
        "caja": _f(info.get("totalCash"), 0), "deuda": _f(info.get("totalDebt"), 0),
        "ebitda": _f(info.get("ebitda"), 0), "ventas": _f(info.get("totalRevenue"), 0),
        "acciones": _f(info.get("sharesOutstanding"), 0), "bpa_futuro": _f(info.get("forwardEps"), 2),
        "payout": _f(info.get("payoutRatio")), "rend_dividendo": _f(info.get("dividendYield")),
        "short_pct": _f(info.get("shortPercentOfFloat")), "insiders": _f(info.get("heldPercentInsiders")),
        "instituciones": _f(info.get("heldPercentInstitutions")),
    }
    if m["fcl"] and m["cap_mercado"]:
        m["rend_fcl"] = _f(m["fcl"] / m["cap_mercado"])
    if m["deuda"] is not None and m["ebitda"]:
        m["deuda_neta_ebitda"] = _f(((m["deuda"] or 0) - (m["caja"] or 0)) / m["ebitda"], 2)

    out = {"tk": a["tk"], "perfil": perfil, "metricas": {k: v for k, v in m.items() if v is not None}}
    if not es_accion:
        try:
            fd = t.funds_data
            th = fd.top_holdings
            if th is not None and not th.empty:
                out["tenencias"] = [{"tk": str(ix), "nombre": str(r.iloc[0]), "peso": _f(r.iloc[-1])} for ix, r in th.iterrows()][:10]
            sw = fd.sector_weightings
            if sw:
                out["sectores"] = {k: _f(v) for k, v in sw.items() if v}
        except Exception as e:  # noqa: BLE001
            print("    fondo:", e)
        return out

    anual = {}
    for nombre, attr, mapa in (("resultados", "income_stmt", RES), ("balance", "balance_sheet", BAL), ("flujo", "cashflow", FLU)):
        try:
            anual[nombre] = _tabla(getattr(t, attr), mapa, 5)
        except Exception as e:  # noqa: BLE001
            print(f"    {attr}:", e)
            anual[nombre] = None
    trim = {}
    for nombre, attr, mapa in (("resultados", "quarterly_income_stmt", RES), ("flujo", "quarterly_cashflow", FLU)):
        try:
            trim[nombre] = _tabla(getattr(t, attr), mapa, 8)
        except Exception as e:  # noqa: BLE001
            print(f"    {attr}:", e)
    # Si Yahoo no trae la ganancia por acción ni las acciones, se estima con las acciones actuales.
    res = anual.get("resultados")
    sh = num(info.get("sharesOutstanding"))
    if res and "bpa" not in res["filas"] and "neta" in res["filas"] and sh:
        res["filas"]["bpa"] = [round(n / sh, 4) if n is not None else None for n in res["filas"]["neta"]]
        res["bpa_estimado"] = True
    out["anual"] = {k: v for k, v in anual.items() if v}
    out["trimestral"] = {k: v for k, v in trim.items() if v}
    out["ratios"] = _serie_ratios(anual.get("resultados"), anual.get("balance"), anual.get("flujo"))
    R = (anual.get("resultados") or {}).get("filas", {})
    F = (anual.get("flujo") or {}).get("filas", {})
    out["crecimiento"] = {k: v for k, v in {
        "ventas": _cagr(R.get("ventas", [])), "bpa": _cagr(R.get("bpa", [])), "fcl": _cagr(F.get("fcl", [])),
        "dividendo": _cagr([d for _, d in (a.get("divs_anuales") or [])[-6:-1]]),
    }.items() if v is not None}
    out["estimaciones"] = _estimaciones(t)
    out["calidad"] = puntaje(out)
    return out


def puntaje(fc: dict) -> dict:
    """Puntaje simple de calidad (0-100) con 8 pruebas, explicadas en castellano."""
    m = fc.get("metricas", {})
    rt = (fc.get("ratios") or {}).get("filas", {})
    cr = fc.get("crecimiento", {})

    def ult(k):
        xs = [v for v in rt.get(k, []) if v is not None]
        return xs[-1] if xs else None

    def prom(k):
        xs = [v for v in rt.get(k, []) if v is not None]
        return sum(xs) / len(xs) if xs else None

    pr = []

    def p(ok, txt, cat):
        if ok is not None:
            pr.append({"ok": bool(ok), "t": txt.replace(" -0 %", " 0 %"), "cat": cat})

    roe = m.get("roe", ult("roe"))
    p(roe > 0.15 if roe is not None else None, f"Rentabilidad sobre patrimonio (ROE) {roe*100:.0f} %, la meta es más de 15 %" if roe is not None else "", "Rentabilidad")
    roic = prom("roic")
    p(roic > 0.10 if roic is not None else None, f"Retorno sobre el capital invertido (ROIC) promedio {roic*100:.0f} %, la meta es más de 10 %" if roic is not None else "", "Rentabilidad")
    mn = m.get("margen_neto")
    p(mn > 0.10 if mn is not None else None, f"Margen neto {mn*100:.0f} %, la meta es más de 10 %" if mn is not None else "", "Rentabilidad")
    cv = cr.get("ventas")
    p(cv > 0.05 if cv is not None else None, f"Ventas crecen {cv*100:.0f} % por año, la meta es más de 5 %" if cv is not None else "", "Crecimiento")
    cb = cr.get("bpa")
    p(cb > 0.07 if cb is not None else None, f"Ganancia por acción crece {cb*100:.0f} % por año, la meta es más de 7 %" if cb is not None else "", "Crecimiento")
    banco = (fc.get("perfil") or {}).get("sector") in ("Financial Services", "Real Estate")
    dn = None if banco else m.get("deuda_neta_ebitda")
    p(dn < 2.5 if dn is not None else None, f"Deuda neta {str(round(dn, 1)).replace('.', ',')} veces el EBITDA, la meta es menos de 2,5" if dn is not None else "", "Solidez")
    cob = None if banco else ult("cobertura_intereses")
    p(cob > 8 if cob is not None else None, f"La ganancia operativa cubre {cob:.0f} veces los intereses, la meta es más de 8" if cob is not None else "", "Solidez")
    fclp = [v for v in ((fc.get("anual") or {}).get("flujo") or {}).get("filas", {}).get("fcl", []) if v is not None]
    p(all(v > 0 for v in fclp) if fclp else None, "Flujo de caja libre positivo todos los años" if fclp and all(v > 0 for v in fclp) else "Tuvo años con flujo de caja libre negativo", "Solidez")
    n = len(pr)
    return {"puntos": round(100 * sum(x["ok"] for x in pr) / n) if n else None, "pruebas": pr}
