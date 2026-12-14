"""Precios durante la rueda: actualiza docs/precios.json con el último precio y el cambio del día.

Es liviano (una sola consulta para todos los activos) y no toca data.json, así no choca con el radar diario.
La página y la app leen este archivo cada pocos minutos y pisan el precio del radar con el más nuevo.
"""
from __future__ import annotations

import json
import math
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent))

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "docs" / "precios.json"
MERCADOS = [("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow Jones"), ("GC=F", "Oro"), ("^TNX", "Bono 10 años EE.UU."),
            ("^MERV", "Merval"), ("^MXX", "IPC México"), ("^IBEX", "IBEX 35"), ("^BVSP", "Bovespa"), ("^IPSA", "IPSA Chile"),
            ("MXN=X", "Dólar en pesos mexicanos"), ("EUR=X", "Dólar en euros"), ("BRL=X", "Dólar en reales"),
            ("CLP=X", "Dólar en pesos chilenos"), ("COP=X", "Dólar en pesos colombianos"), ("PEN=X", "Dólar en soles")]


def _ok(v):
    try:
        v = float(v)
        return v if v > 0 and not math.isnan(v) else None
    except (TypeError, ValueError):
        return None


def _guardar(precios: dict, mercados: list, total: int, cripto: dict | None = None, fuente: str = "yahoo"):
    if len(precios) < total / 2:
        raise SystemExit(f"Muy pocos precios leídos ({len(precios)} de {total}): no se guarda nada.")
    ahora = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
    salida = {"actualizado": ahora.isoformat(timespec="minutes"), "fuente": fuente, "precios": precios, "mercados": mercados}
    if cripto:
        salida["cripto"] = cripto
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{ahora:%H:%M} · {len(precios)} precios, {len(mercados)} mercados, {len(cripto or {})} cripto ({fuente})")


def precios_cripto() -> dict:
    """Con la clave paga de CoinGecko, el precio de las cripto también sale de acá (la app deja de consultarlo)."""
    import cripto as cg

    if not cg.clave_pro():
        return {}
    try:
        data = json.loads((RAIZ / "docs" / "data.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    ids = {a["cg_id"]: tk for tk, a in (data.get("activos") or {}).items() if a.get("clase") == "cripto" and a.get("cg_id")}
    out = {}
    lista = list(ids)
    for i in range(0, len(lista), 200):
        try:
            j = cg._get(f"{cg.CG_PRO}/simple/price", {"ids": ",".join(lista[i:i + 200]), "vs_currencies": "usd",
                                                       "include_24hr_change": "true"})
        except Exception as e:  # noqa: BLE001
            print("cripto:", e)
            continue
        for cid, v in (j or {}).items():
            p = _ok(v.get("usd"))
            if p and cid in ids:
                ch = v.get("usd_24h_change")
                out[ids[cid]] = {"p": p, "ch": round(ch, 2) if isinstance(ch, (int, float)) else None}
    return out


def main_licenciada(cfg: dict):
    import fuente_licenciada as fl

    fl.configurar(cfg, "creditos_precios_por_minuto")
    tks = [a["tk"].upper() for a in cfg["activos"] if not fl.es_merval(a["tk"])]
    cotiz = fl.cotizaciones([fl.simbolo(t) for t in tks] + [s for s, _ in fl.MERCADOS])
    precios = {}
    for tk in tks:
        q = cotiz.get(fl.simbolo(tk))
        p = _ok((q or {}).get("close"))
        if p:
            ch = fl.num(q.get("percent_change"))
            precios[tk] = {"p": round(p, 4), "ch": round(ch, 2) if ch is not None else None}
    _guardar(precios, fl.mercados(cotiz), len(tks), precios_cripto(), "twelvedata")


def main():
    import proveedor

    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
    if proveedor.acciones_licenciadas(cfg):
        return main_licenciada(cfg)
    import yfinance as yf

    tks = [a["tk"].upper() for a in cfg["activos"]]
    todos = tks + [m[0] for m in MERCADOS]
    df = yf.download(todos, period="5d", interval="1d", auto_adjust=False, progress=False, threads=True)
    close = df["Close"]
    precios, mercados = {}, []
    for tk in todos:
        if tk not in close.columns:
            continue
        s = close[tk].dropna()
        if len(s) < 2:
            continue
        p, prev = _ok(s.iloc[-1]), _ok(s.iloc[-2])
        if not p or not prev:
            continue
        ch = round((p / prev - 1) * 100, 2)
        if tk in tks:
            precios[tk] = {"p": round(p, 4), "ch": ch}
        else:
            nom = dict(MERCADOS)[tk]
            mercados.append({"tk": tk, "nombre": nom, "valor": round(p, 2), "ch": ch})
    mercados.sort(key=lambda m: [x[0] for x in MERCADOS].index(m["tk"]))
    _guardar(precios, mercados, len(tks), precios_cripto())


if __name__ == "__main__":
    main()
