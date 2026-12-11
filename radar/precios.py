"""Precios durante la rueda: actualiza docs/precios.json con el último precio y el cambio del día.

Es liviano (una sola consulta para todos los activos) y no toca data.json, así no choca con el radar diario.
La página y la app leen este archivo cada pocos minutos y pisan el precio del radar con el más nuevo.
"""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yfinance as yf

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


def main():
    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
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
    if len(precios) < len(tks) / 2:
        raise SystemExit(f"Muy pocos precios leídos ({len(precios)} de {len(tks)}): no se guarda nada.")
    ahora = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
    SALIDA.write_text(json.dumps({"actualizado": ahora.isoformat(timespec="minutes"), "precios": precios,
                                  "mercados": mercados}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{ahora:%H:%M} · {len(precios)} precios y {len(mercados)} índices")


if __name__ == "__main__":
    main()
