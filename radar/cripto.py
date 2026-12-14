"""Criptomonedas: el top por capitalización (sin stablecoins) más las que agregues en config.json.

Fuentes gratuitas: CoinGecko (ranking, máximo histórico), Yahoo Finance vía yfinance (historial largo)
y alternative.me (índice de Miedo y Codicia). Ninguna necesita clave.

Con el secret COINGECKO_API_KEY (plan pago, con licencia comercial) usa la API Pro de CoinGecko para todo,
incluido el historial, y no consulta Yahoo. El plan Basic trae solo 2 años de historia: el promedio de
200 semanas queda vacío y se usan las demás pruebas.
"""
from __future__ import annotations

import os
import time

import pandas as pd
import requests

from analisis import num, rsi

UA = {"User-Agent": "radar-inversiones/1.0", "Accept": "application/json"}
CG = "https://api.coingecko.com/api/v3"
CG_PRO = "https://pro-api.coingecko.com/api/v3"


def clave_pro() -> str:
    return os.getenv("COINGECKO_API_KEY", "").strip()


def url_base() -> str:
    return CG_PRO if clave_pro() else CG


def _cabeceras() -> dict:
    return {**UA, "x-cg-pro-api-key": clave_pro()} if clave_pro() else UA

# Stablecoins y versiones "envueltas" o en staking: no son inversiones distintas, se excluyen del top.
NO_CUENTAN = {
    "usdt", "usdc", "dai", "usde", "usds", "fdusd", "tusd", "pyusd", "busd", "usdd", "rlusd", "usd1", "usdtb", "susde",
    "bsc-usd", "usdf", "gho", "frax", "lusd", "eurc",
    "steth", "wsteth", "wbtc", "weth", "weeth", "cbbtc", "wbeth", "reth", "meth", "jitosol", "msol", "lbtc", "solvbtc",
}


def _get(url, params=None, intentos=3):
    for i in range(intentos):
        r = requests.get(url, params=params, headers=_cabeceras() if url.startswith(url_base()) else UA, timeout=30)
        if r.status_code == 429:  # límite de consultas de CoinGecko: esperar y reintentar
            time.sleep(20 * (i + 1))
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"demasiadas consultas a {url}")


def es_estable(m: dict) -> bool:
    sym = (m.get("symbol") or "").lower()
    if sym in NO_CUENTAN or "_" in sym or "heloc" in (m.get("id") or ""):
        return True
    # Fondos tokenizados (money market, letras del Tesoro): no son cripto, rinden como un plazo fijo.
    nom = (m.get("name") or "").lower()
    if any(w in nom for w in ("fund", "overnight", "treasury", "money market", "t-bill", "dollar yield", "usyc", "tether gold", "pax gold")):
        return True
    p = num(m.get("current_price"))
    ch = num(m.get("price_change_percentage_30d_in_currency"))
    # Precio pegado a 1 dólar: stablecoin o token atado al dólar, aunque no figure en la lista.
    return bool(p and 0.97 <= p <= 1.03 and (ch is None or abs(ch) < 3))


def ranking(top: int, extra_ids: list[str]) -> list[dict]:
    base = {"vs_currency": "usd", "price_change_percentage": "24h,7d,30d,1y"}
    mercado = _get(f"{url_base()}/coins/markets", {**base, "order": "market_cap_desc", "per_page": min(250, top + 60), "page": 1})
    elegidas = [m for m in mercado if not es_estable(m)][:top]
    faltan = [i for i in extra_ids if i not in {m["id"] for m in elegidas}]
    if faltan:
        elegidas += _get(f"{url_base()}/coins/markets", {**base, "ids": ",".join(faltan)})
    return elegidas


def miedo_codicia():
    try:
        d = _get("https://api.alternative.me/fng/", {"limit": 1})["data"][0]
        trad = {"Extreme Fear": "Miedo extremo", "Fear": "Miedo", "Neutral": "Neutral",
                "Greed": "Codicia", "Extreme Greed": "Codicia extrema"}
        return {"valor": int(d["value"]), "texto": trad.get(d["value_classification"], d["value_classification"])}
    except Exception as e:  # noqa: BLE001
        print("Miedo y Codicia: no disponible:", e)
        return None


def historial(m: dict) -> pd.Series | None:
    """Cierres diarios. Primero Yahoo (años de historia); si no coincide con CoinGecko, el último año de CoinGecko."""
    precio = num(m.get("current_price"))
    if clave_pro():
        return historial_pro(m)
    try:
        import yfinance as yf
        h = yf.Ticker(f"{m['symbol'].upper()}-USD").history(period="max", auto_adjust=False)
        c = h["Close"].dropna() if h is not None and not h.empty else None
        if c is not None and len(c) > 60 and precio and abs(c.iloc[-1] / precio - 1) < 0.1:
            c.index = c.index.tz_localize(None) if getattr(c.index, "tz", None) is not None else c.index
            return c
    except Exception as e:  # noqa: BLE001
        print(f"  {m['symbol']}: Yahoo sin datos ({e})")
    try:
        time.sleep(3)
        d = _get(f"{CG}/coins/{m['id']}/market_chart", {"vs_currency": "usd", "days": 365, "interval": "daily"})
        s = pd.Series([p[1] for p in d["prices"]], index=pd.to_datetime([p[0] for p in d["prices"]], unit="ms"))
        return s.dropna()
    except Exception as e:  # noqa: BLE001
        print(f"  {m['symbol']}: CoinGecko sin historial ({e})")
        return None


def historial_pro(m: dict, dias: int = 730) -> pd.Series | None:
    """Cierres diarios desde la API Pro de CoinGecko (el plan Basic llega a 2 años)."""
    try:
        time.sleep(0.3)
        d = _get(f"{CG_PRO}/coins/{m['id']}/market_chart", {"vs_currency": "usd", "days": dias, "interval": "daily"})
        s = pd.Series([p[1] for p in d["prices"]], index=pd.to_datetime([p[0] for p in d["prices"]], unit="ms"))
        s = s[~s.index.normalize().duplicated(keep="last")]
        return s.dropna()
    except Exception as e:  # noqa: BLE001
        print(f"  {m['symbol']}: CoinGecko sin historial ({e})")
        return None


def evaluar_cripto(m: dict, c: pd.Series | None) -> dict:
    sym = m["symbol"].upper()
    p = num(m.get("current_price"))
    a = {
        "tk": sym, "cg_id": m["id"], "nombre": m.get("name") or sym, "clase": "cripto", "tipo": "CRYPTOCURRENCY",
        "ratio": 1, "precio": p, "rank": m.get("market_cap_rank"), "mcap": num(m.get("market_cap")),
        "ch24": num(m.get("price_change_percentage_24h_in_currency")),
        "ch7": num(m.get("price_change_percentage_7d_in_currency")),
        "ch1y": num(m.get("price_change_percentage_1y_in_currency")),
        "ath": num(m.get("ath")), "caida_ath": num(m.get("ath_change_percentage")),
        "ma200": None, "ma200s": None, "mayer": None, "rsi": None, "serie": [],
        "fecha_precio": (m.get("last_updated") or "")[:10],
    }
    if c is not None and len(c) >= 30:
        a["rsi"] = rsi(c.iloc[-300:])
        if len(c) >= 200:
            a["ma200"] = round(float(c.iloc[-200:].mean()), 6)
            a["mayer"] = round(p / a["ma200"], 2) if p else None
        semanal = c.resample("W").last().dropna()
        if len(semanal) >= 200:
            a["ma200s"] = round(float(semanal.iloc[-200:].mean()), 6)
        mens = c.resample("ME").last().dropna().iloc[-120:]
        a["serie"] = [[ix.strftime("%Y-%m"), round(float(v), 6)] for ix, v in mens.items()]

    checks = []
    if a["mayer"] is not None:
        checks.append({"ok": a["mayer"] < 1, "t": f"Múltiplo de Mayer {a['mayer']:.2f}".replace(".", ",") +
                       (": debajo de su promedio de 200 días" if a["mayer"] < 1 else "")})
    if a["ma200s"] and p:
        checks.append({"ok": p < a["ma200s"] * 1.1, "t": "Cerca o debajo de su promedio de 200 semanas" if p < a["ma200s"] * 1.1 else "Bien arriba de su promedio de 200 semanas"})
    if a["rsi"] is not None:
        checks.append({"ok": a["rsi"] < 40, "t": f"RSI {a['rsi']:.0f}" + (": sobrevendida" if a["rsi"] < 30 else ": sobrecomprada" if a["rsi"] > 70 else "")})
    if a["caida_ath"] is not None:
        checks.append({"ok": a["caida_ath"] <= -50, "t": f"{-a['caida_ath']:.0f} % debajo de su máximo histórico" if a["caida_ath"] < -1 else "En su máximo histórico"})
    for ch in checks:
        ch["ok"] = bool(ch["ok"])
    a["checks"] = checks
    a["puntos"] = sum(ch["ok"] for ch in checks)

    if not p or len(checks) < 2:
        a["estado"] = "sin_datos"
    elif (a["mayer"] or 0) > 2.4 or (a["rsi"] or 0) > 80 or ((a["mayer"] or 0) > 2 and (a["rsi"] or 0) > 70):
        a["estado"] = "euforia"
    elif a["puntos"] >= 2:
        a["estado"] = "acumulacion"
    else:
        a["estado"] = "neutral"
    return a


def leer_criptos(cfg: dict) -> tuple[dict, dict | None, list[str]]:
    c = cfg.get("cripto") or {}
    out, errores = {}, []
    try:
        lista = ranking(int(c.get("top", 10)), c.get("extra", []))
    except Exception as e:  # noqa: BLE001
        return {}, miedo_codicia(), [f"cripto: no se pudo leer el ranking ({e})"]
    for m in lista:
        print("Leyendo cripto", m["symbol"].upper())
        try:
            a = evaluar_cripto(m, historial(m))
            a["extra"] = m["id"] in c.get("extra", [])
            out[a["tk"]] = a
        except Exception as e:  # noqa: BLE001
            errores.append(f"{m['symbol'].upper()}: {e}")
    return out, miedo_codicia(), errores
