"""Portafolios modelo por perfil de inversor, armados con lo que el radar ve hoy.

Son ejemplos educativos: la mezcla por tipo de activo es fija y los nombres se eligen
entre los que hoy están mejor ubicados (primero los que están para comprar).
"""
from __future__ import annotations

ORDEN = {"barata": 0, "acumulacion": 0, "justa": 1, "neutral": 1, "cara": 2, "euforia": 2, "alerta": 3, "sin_datos": 9}


def _score(a):
    return (ORDEN.get(a.get("estado"), 9), -(a.get("margen") if a.get("margen") is not None else -999),
            a.get("mayer") or 9, a.get("rank") or 999)


CALIDAD = {"AAPL", "MSFT", "GOOGL", "AMZN", "BRK-B", "JPM", "V", "MA", "AVGO", "COST", "LLY", "UNH", "ASML", "TSM", "META", "NVDA", "ORCL", "ADBE"}


def _mejores(activos, clase, n, excluir=(), tipo=None, solo=None, rank_max=None):
    pool = [a for a in activos.values() if a.get("clase") == clase and a["tk"] not in excluir
            and a.get("estado") not in ("sin_datos", "alerta") and (tipo is None or a.get("tipo") == tipo)
            and (solo is None or a["tk"] in solo) and (rank_max is None or (a.get("rank") or 999) <= rank_max)]
    return sorted(pool, key=_score)[:n]


def _fijo(activos, tk, pct, rol):
    a = activos.get(tk)
    return {"tk": tk, "pct": pct, "rol": rol, "estado": a.get("estado") if a else None,
            "nombre": a.get("nombre") if a else tk, "precio": a.get("precio") if a else None}


def _texto(nombre, pct, detalle):
    return {"tk": None, "pct": pct, "rol": nombre, "detalle": detalle}


def _reparto(activos, lista, pct_total, rol):
    if not lista:
        return []
    cada = round(pct_total / len(lista), 1)
    return [dict(_fijo(activos, a["tk"], cada, rol)) for a in lista]


def armar(activos: dict) -> list[dict]:
    div3 = _mejores(activos, "div", 3, tipo="EQUITY")
    div4 = _mejores(activos, "div", 4, tipo="EQUITY")
    cal5 = _mejores(activos, "accion", 5, solo=CALIDAD)
    crec7 = _mejores(activos, "accion", 7)
    arg3 = _mejores(activos, "arg", 3)
    cri2 = _mejores(activos, "cripto", 2, excluir=("BTC", "ETH", "LEO"), rank_max=15)

    p = []
    p.append({"id": "corto", "nombre": "Corto plazo", "para": "Plata que vas a usar en menos de un año",
              "riesgo": 1, "horizonte": "Menos de 1 año",
              "idea": "Lo importante es no perder. Casi todo va a algo que no baja de precio y se puede sacar rápido.",
              "items": [_texto("Liquidez en dólares", 50, "Cuenta remunerada o fondo money market en dólares"),
                        _texto("Bonos cortos en dólares", 30, "Bonos u obligaciones negociables que vencen en menos de un año"),
                        _fijo(activos, "GLD", 20, "Oro")]})
    p.append({"id": "pasivo", "nombre": "Pasivo", "para": "Querés invertir sin estar mirando el mercado",
              "riesgo": 2, "horizonte": "5 años o más",
              "idea": "Pocos fondos que replican el mercado entero. Comprás todos los meses lo mismo y te olvidás.",
              "items": [_fijo(activos, "SPY", 50, "Índice EE. UU."), _fijo(activos, "VIG", 20, "Dividendos crecientes"),
                        _fijo(activos, "VEA", 15, "Resto del mundo"), _fijo(activos, "GLD", 15, "Oro")]})
    p.append({"id": "mediano", "nombre": "Mediano plazo", "para": "Un objetivo en 1 a 3 años, como el terreno",
              "riesgo": 2, "horizonte": "1 a 3 años",
              "idea": "Mitad seguro, mitad crecimiento moderado. Si el mercado cae, la parte segura te sostiene.",
              "items": [_texto("Bonos en dólares", 35, "Bonos soberanos u obligaciones negociables en dólares"),
                        _fijo(activos, "SPY", 25, "Índice EE. UU.")] + _reparto(activos, div3, 25, "Dividendos")
                       + [_fijo(activos, "GLD", 15, "Oro")]})
    p.append({"id": "largo", "nombre": "Largo plazo", "para": "Jubilación o un objetivo a más de 5 años",
              "riesgo": 3, "horizonte": "5 años o más",
              "idea": "Base en índices, más empresas de calidad y dividendos, con una parte chica en oro y cripto.",
              "items": [_fijo(activos, "SPY", 25, "Índice EE. UU."), _fijo(activos, "QQQ", 10, "Tecnología")]
                       + _reparto(activos, cal5, 25, "Empresas de calidad") + _reparto(activos, div4, 20, "Dividendos")
                       + [_fijo(activos, "GLD", 10, "Oro"), _fijo(activos, "BTC", 7, "Cripto"), _fijo(activos, "ETH", 3, "Cripto")]})
    p.append({"id": "agresivo", "nombre": "Agresivo", "para": "Buscás más rendimiento y bancás caídas fuertes",
              "riesgo": 5, "horizonte": "3 años o más",
              "idea": "Más crecimiento, acciones argentinas y cripto. Puede caer 40 % o más en un mal año.",
              "items": _reparto(activos, crec7, 35, "Crecimiento") + _reparto(activos, arg3, 15, "Argentinas")
                       + [_fijo(activos, "QQQ", 10, "Tecnología"), _fijo(activos, "BTC", 15, "Cripto"), _fijo(activos, "ETH", 10, "Cripto")]
                       + _reparto(activos, cri2, 10, "Cripto")
                       + [_fijo(activos, "SMH", 5, "Semiconductores")]})
    for x in p:
        tot = sum(i["pct"] for i in x["items"])
        if x["items"] and abs(tot - 100) > 0.01:  # ajusta redondeos en el último ítem
            x["items"][-1]["pct"] = round(x["items"][-1]["pct"] + 100 - tot, 1)
    return p
