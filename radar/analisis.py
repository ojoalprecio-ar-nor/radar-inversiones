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
    eps, g, aaa = num(eps), num(g), num(aaa)
    if not eps or eps <= 0 or g is None or not aaa or aaa <= 0:
        return None
    g = min(max(g, 0), 15)
    return round(eps * (8.5 + 2 * g) * 4.4 / aaa, 2)


def dcf(fcf, acciones, g, tasa=9.0, terminal=2.5):
    fcf, acciones, g = num(fcf), num(acciones), num(g)
    if not fcf or fcf <= 0 or not acciones or acciones <= 0:
        return None
    g = min(max(g if g is not None else 3, 0), 12) / 100
    r, gt = tasa / 100, terminal / 100
    if r <= gt:
        return None
    f = fcf / acciones
    total = 0.0
    for n in range(1, 6):
        f *= 1 + g
        total += f / (1 + r) ** n
    total += f * (1 + gt) / (r - gt) / (1 + r) ** 5
    return round(total, 2)


def evaluar(a: dict, reglas: dict) -> dict:
    """Agrega valor justo, margen, condiciones cumplidas y estado (barata / justa / cara / sin_datos)."""
    # Valor por dividendo: el dividendo de hoy dividido por el rendimiento promedio de 5 años.
    # Sirve para empresas maduras que pagan dividendos, donde Graham y el flujo de caja suelen quedarse cortos.
    a["dy_fair"] = None
    if a.get("div_ttm") and a.get("yield5") and a["yield5"] >= 1:
        a["dy_fair"] = round(a["div_ttm"] / (a["yield5"] / 100), 2)
    clasicos = [v for v in (a.get("graham"), a.get("dcf")) if v]
    base = sum(clasicos) / len(clasicos) if clasicos else None
    if a.get("clase") in ("accion", "arg", "merval") and a.get("target") and a.get("precio"):
        # Empresas de crecimiento: Graham y el flujo de caja quedan muy cortos, así que suma el precio objetivo de los analistas.
        refs = clasicos + [a["target"]]
        a["valor_justo"] = round(sum(refs) / len(refs), 2)
    elif a["dy_fair"] and a.get("clase") == "div":
        a["valor_justo"] = round((a["dy_fair"] + base) / 2, 2) if base else a["dy_fair"]
    else:
        a["valor_justo"] = round(base, 2) if base else None
    p = a.get("precio")
    a["margen"] = round((a["valor_justo"] - p) / a["valor_justo"] * 100, 1) if a["valor_justo"] and p else None
    if a["margen"] is not None and a["margen"] > 60:
        # Un descuento tan grande casi siempre es un error de datos (por ejemplo, moneda distinta): no se usa.
        a["valor_justo"], a["margen"], a["valor_dudoso"] = None, None, True

    checks = []
    m = a["margen"]
    if m is not None:
        checks.append({"ok": m >= reglas["margen_min"],
                       "t": "Cotiza en su valor justo" if abs(m) < 1 else f"Cotiza {m:.0f} % debajo de su valor justo" if m >= 0 else f"Cotiza {-m:.0f} % arriba de su valor justo"})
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

    if not p or len(checks) < 2:
        a["estado"] = "sin_datos"
    elif a.get("recorte") and a.get("clase") == "div" and a.get("tipo") == "EQUITY":
        a["estado"] = "alerta"
    elif m is not None and m < -reglas.get("margen_cara", 20):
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
        return m >= reglas["margen_min"] and a["puntos"] >= reglas["min_condiciones"]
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
