"""Lectura de datos de internet: Yahoo Finance (yfinance), FRED y DolarApi."""
from __future__ import annotations

import io
import time
from datetime import date, datetime, timezone

import pandas as pd
import requests
import yfinance as yf

from analisis import dcf, dividendos, graham, num, rsi

UA = {"User-Agent": "radar-inversiones/1.0"}


def aaa_fred():
    """Rendimiento del bono corporativo AAA de Moody's (serie AAA de la Reserva Federal de St. Louis)."""
    try:
        r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=AAA", headers=UA, timeout=60)
        r.raise_for_status()
        df = pd.read_csv(io.StringIO(r.text))
        v = pd.to_numeric(df.iloc[:, 1], errors="coerce").dropna()
        val = float(v.iloc[-1])
        return val if 1 < val < 15 else None
    except Exception as e:  # noqa: BLE001
        print("AAA: no se pudo leer FRED:", e)
        return None


def dolar_mep():
    try:
        r = requests.get("https://dolarapi.com/v1/dolares/bolsa", headers=UA, timeout=20)
        r.raise_for_status()
        v = num(r.json().get("venta"))
        return v if v and v > 0 else None
    except Exception as e:  # noqa: BLE001
        print("MEP: no se pudo leer DolarApi:", e)
        return None


def crecimiento(t: yf.Ticker, info: dict):
    """Crecimiento esperado de ganancias en %: largo plazo de analistas, o el del próximo año."""
    try:
        ge = t.growth_estimates
        if ge is not None and not ge.empty and "stockTrend" in ge.columns:
            for per in ("LTG", "+5y", "+1y", "0y"):
                if per in ge.index:
                    v = num(ge.loc[per, "stockTrend"])
                    if v is not None:
                        return round(v * 100, 2), per
    except Exception as e:  # noqa: BLE001
        print("  crecimiento:", e)
    v = num(info.get("earningsGrowth"))
    return (round(v * 100, 2), "último año") if v is not None else (None, None)


MERCADOS = [("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow Jones"), ("GC=F", "Oro"), ("^TNX", "Bono 10 años EE.UU."),
            ("^MERV", "Merval"), ("^MXX", "IPC México"), ("^IBEX", "IBEX 35"), ("^BVSP", "Bovespa"), ("^IPSA", "IPSA Chile"),
            ("MXN=X", "Dólar en pesos mexicanos"), ("EUR=X", "Dólar en euros"), ("BRL=X", "Dólar en reales"),
            ("CLP=X", "Dólar en pesos chilenos"), ("COP=X", "Dólar en pesos colombianos"), ("PEN=X", "Dólar en soles")]


def mercados() -> list[dict]:
    """Índices de referencia para la cinta de la app: valor y cambio del día."""
    out = []
    for tk, nom in MERCADOS:
        try:
            c = yf.Ticker(tk).history(period="7d")["Close"].dropna()
            if len(c) >= 2:
                out.append({"tk": tk, "nombre": nom, "valor": round(float(c.iloc[-1]), 2),
                            "ch": round((float(c.iloc[-1]) / float(c.iloc[-2]) - 1) * 100, 2)})
        except Exception as e:  # noqa: BLE001
            print("mercado", tk, e)
    return out


CONSENSO = {"strong_buy": "Compra fuerte", "buy": "Compra", "hold": "Mantener",
            "underperform": "Debajo del mercado", "sell": "Venta", "none": None}


def leer_activo(tk: str, aaa: float, cfg: dict, hoy: date, intentos: int = 3) -> dict:
    ultimo = None
    for i in range(intentos):
        try:
            return _leer(tk, aaa, cfg, hoy)
        except Exception as e:  # noqa: BLE001
            ultimo = e
            espera = 10 * (i + 1)
            print(f"  {tk}: error ({e}); reintento en {espera} s")
            time.sleep(espera)
    raise RuntimeError(f"{tk}: {ultimo}")


def _leer(tk: str, aaa: float, cfg: dict, hoy: date) -> dict:
    t = yf.Ticker(tk)
    hist = t.history(period="10y", auto_adjust=False)
    if hist is None or hist.empty:
        raise RuntimeError("sin historial de precios")
    try:
        info = t.info or {}
    except Exception as e:  # noqa: BLE001
        print(f"  {tk}: sin ficha ({e})")
        info = {}

    closes = hist["Close"].dropna()
    precio = num(closes.iloc[-1])
    tipo = info.get("quoteType") or ("CRYPTOCURRENCY" if tk.endswith("-USD") else None)
    a = {
        "tk": tk,
        "nombre": info.get("shortName") or info.get("longName") or tk,
        "sector": info.get("sector"),
        "tipo": tipo,
        "moneda": "ARS" if tk.endswith(".BA") else (info.get("currency") or "USD"),
        "precio": round(precio, 4) if precio else None,
        "fecha_precio": closes.index[-1].strftime("%Y-%m-%d"),
        "ch24": round((float(closes.iloc[-1]) / float(closes.iloc[-2]) - 1) * 100, 2) if len(closes) > 1 else None,
        "max52": round(float(closes.iloc[-252:].max()), 2),
        "min52": round(float(closes.iloc[-252:].min()), 2),
        "ma200": round(float(closes.iloc[-200:].mean()), 2) if len(closes) >= 200 else None,
        "rsi": rsi(closes.iloc[-300:]),
        "eps": num(info.get("trailingEps")),
        "pe": num(info.get("trailingPE")),
        "payout": round(num(info.get("payoutRatio")) * 100, 1) if num(info.get("payoutRatio")) is not None else None,
        "target": num(info.get("targetMeanPrice")),
        "consenso": CONSENSO.get(info.get("recommendationKey") or "none"),
        "n_analistas": info.get("numberOfAnalystOpinions"),
    }
    a.update(dividendos(hist, precio, hoy))
    try:  # próxima fecha de corte anunciada (si Yahoo la tiene y es futura)
        ex = info.get("exDividendDate")
        if ex:
            fx = datetime.fromtimestamp(int(ex), tz=timezone.utc).date()
            if fx >= hoy:
                a["prox_div"] = fx.isoformat()
    except Exception:  # noqa: BLE001
        pass

    es_accion = tipo == "EQUITY"
    # Si la empresa presenta sus balances en otra moneda (pesos, yuanes, euros), la ganancia por acción
    # y el flujo de caja no se pueden comparar con el precio en dólares: no se calculan Graham ni DCF.
    a["moneda_balance"] = info.get("financialCurrency")
    if es_accion and a["moneda_balance"] not in (None, "USD"):
        a["g"], a["graham"], a["dcf"] = None, None, None
    elif es_accion:
        g, g_fuente = crecimiento(t, info)
        a["g"], a["g_fuente"] = g, g_fuente
        a["graham"] = graham(a["eps"], g, aaa)
        a["dcf"] = dcf(info.get("freeCashflow"), info.get("sharesOutstanding"), g,
                       cfg["tasa_descuento"], cfg["crecimiento_terminal"])
    else:
        a["g"] = a["graham"] = a["dcf"] = None

    mens = closes.copy()
    if getattr(mens.index, "tz", None) is not None:
        mens.index = mens.index.tz_localize(None)
    mens = mens.resample("ME").last().dropna().iloc[-120:]
    a["serie"] = [[ix.strftime("%Y-%m"), round(float(v), 2)] for ix, v in mens.items()]

    # Ficha completa (estados contables, ratios, estimaciones): va a docs/fichas/<TK>.json
    if tipo in ("EQUITY", "ETF"):
        try:
            from ficha import ficha
            fc = ficha(t, info, a)
            m = fc.get("metricas", {})
            a["resumen"] = {k: m.get(k) for k in ("cap_mercado", "pe_futuro", "roe", "margen_neto",
                                                   "deuda_neta_ebitda", "crec_ventas", "beta") if m.get(k) is not None}
            if fc.get("calidad", {}).get("puntos") is not None:
                a["calidad"] = fc["calidad"]["puntos"]
            a["_ficha"] = fc
        except Exception as e:  # noqa: BLE001
            print(f"  {tk}: ficha incompleta ({e})")
    return a
