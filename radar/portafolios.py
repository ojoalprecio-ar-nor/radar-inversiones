"""Portafolios modelo por perfil de inversor, armados con lo que el radar ve hoy.

Son ejemplos educativos. La mezcla por tipo de activo es fija; los nombres se eligen así:
- Primero calidad del negocio (puntaje de 0 a 100), después precio (margen frente al valor justo).
- Nunca entra algo marcado "cara", "euforia" o "revisar" (dividendo recortado).
- Diversificado: tope de empresas por sector.
- Cripto: solo las grandes y con uso real (nada de monedas "meme").
Si con las reglas estrictas no alcanzan los nombres, se aflojan de a poco.
"""
from __future__ import annotations

MALOS = {"cara", "euforia", "alerta", "sin_datos"}
MEMES = {"DOGE", "SHIB", "PEPE", "BONK", "WIF", "FLOKI", "TRUMP", "PENGU", "FARTCOIN", "SPX", "MOG", "BRETT", "POPCAT"}
CICLICAS = {"Basic Materials", "Energy"}  # mineras y petroleras: dependen del precio de lo que venden
CRIPTO_OK = {"SOL", "XRP", "BNB", "ADA", "LINK", "AVAX", "DOT", "LTC", "XLM", "TON", "SUI", "HBAR", "NEAR", "ATOM", "TRX", "NEXO"}


def _num(v, d=None):
    return v if isinstance(v, (int, float)) else d


def _puntaje(a):
    """Calidad pesa más que lo barata que esté; el margen se limita para no premiar datos dudosos."""
    q = _num(a.get("calidad"), 40)
    m = max(-30, min(35, _num(a.get("margen"), 0)))
    extra = 8 if a.get("estado") in ("barata", "acumulacion") else 0
    return q + m * 0.7 + extra


def _elegir(cands, n, por_sector=1):
    """Los mejores n, con tope de empresas por sector."""
    out, sect = [], {}
    for a in sorted(cands, key=_puntaje, reverse=True):
        s = a.get("sector") or a["tk"]
        if sect.get(s, 0) >= por_sector:
            continue
        out.append(a)
        sect[s] = sect.get(s, 0) + 1
        if len(out) == n:
            break
    return out


def _acciones(activos, clases, n, q_min, por_sector=1, extra=None):
    """Acciones (no ETF) de esas clases, sin estados malos, aflojando calidad si faltan."""
    base = [a for a in activos.values() if a.get("clase") in clases and a.get("tipo") == "EQUITY"
            and a.get("estado") not in MALOS and a.get("moneda", "USD") == "USD" and (extra is None or extra(a))]
    for q in (q_min, q_min - 10, q_min - 20):
        sel = _elegir([a for a in base if _num(a.get("calidad"), -1) >= q], n, por_sector)
        if len(sel) == n:
            return sel
    return sel


def _es_dividendo_solido(a):
    y = _num(a.get("yield"), 0)
    return (2 <= y <= 6.5 and not a.get("recorte") and _num(a.get("anios_suba"), 0) >= 5
            and _num(a.get("payout"), 60) <= 85)


def _crece(a):
    r = a.get("resumen") or {}
    return _num(r.get("crec_ventas"), 0) >= 0.06 or _num(a.get("calidad"), 0) >= 80


def _cripto_alt(activos, n):
    c = [a for a in activos.values() if a.get("clase") == "cripto" and a["tk"] in CRIPTO_OK and a["tk"] not in MEMES
         and (a.get("rank") or 999) <= 20 and a.get("estado") not in ("euforia", "sin_datos")]
    return sorted(c, key=lambda a: (0 if a.get("estado") == "acumulacion" else 1, a.get("rank") or 999))[:n]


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
    return [_fijo(activos, a["tk"], cada, rol) for a in lista]


def armar(activos: dict) -> list[dict]:
    todas = ("accion", "div")
    calidad4 = _acciones(activos, todas, 4, 80, extra=lambda a: a.get("sector") not in CICLICAS
                         and _num((a.get("resumen") or {}).get("cap_mercado"), 0) >= 1e11
                         and _num((a.get("resumen") or {}).get("beta"), 1) <= 1.4)
    excl = {a["tk"] for a in calidad4}
    div3 = _acciones(activos, todas, 3, 60, extra=lambda a: _es_dividendo_solido(a) and a["tk"] not in excl)
    excl |= {a["tk"] for a in div3}
    crec7 = _acciones(activos, ("accion",), 7, 70, por_sector=2, extra=lambda a: _crece(a) and a["tk"] not in excl
                     and a.get("sector") not in CICLICAS)
    arg3 = _acciones(activos, ("arg",), 3, 45)
    alt2 = _cripto_alt(activos, 2)

    p = []
    p.append({"id": "corto", "nombre": "Corto plazo", "para": "Plata que vas a usar en menos de un año",
              "riesgo": 1, "horizonte": "Menos de 1 año",
              "idea": "Lo importante es no perder. Nada de acciones ni cripto: en un año pueden caer y no te da el tiempo para esperar.",
              "items": [_texto("Liquidez en dólares", 60, "Caución o fondo money market en dólares en tu broker"),
                        _texto("Bonos cortos en dólares", 40, "Letras o bonos que vencen en menos de un año (si tenés cuenta afuera: SHY o SGOV)")]})
    p.append({"id": "mediano", "nombre": "Mediano plazo", "para": "Un objetivo en 1 a 3 años, como comprar un terreno o un auto",
              "riesgo": 2, "horizonte": "1 a 3 años",
              "idea": "Mayoría en renta fija para llegar al objetivo; una parte en índices y dividendos para ganarle a la inflación del dólar.",
              "items": [_texto("Bonos en dólares", 45, "Bonos u obligaciones negociables en dólares de empresas sólidas"),
                        _texto("Liquidez en dólares", 10, "Para no tener que vender en una baja"),
                        _fijo(activos, "SPY", 20, "Índice EE. UU."), _fijo(activos, "VIG", 15, "Dividendos crecientes"),
                        _fijo(activos, "GLD", 10, "Oro")]})
    p.append({"id": "pasivo", "nombre": "Pasivo", "para": "Querés invertir sin estar mirando el mercado",
              "riesgo": 2, "horizonte": "5 años o más",
              "idea": "Pocos fondos que replican el mercado entero. Comprás todos los meses lo mismo y no elegís empresas.",
              "items": [_fijo(activos, "SPY", 50, "Índice EE. UU."), _fijo(activos, "VIG", 15, "Dividendos crecientes"),
                        _fijo(activos, "VEA", 15, "Países desarrollados"), _fijo(activos, "EEM", 5, "Países emergentes"),
                        _fijo(activos, "GLD", 15, "Oro")]})
    p.append({"id": "largo", "nombre": "Largo plazo", "para": "Jubilación o un objetivo a más de 5 años",
              "riesgo": 3, "horizonte": "5 años o más",
              "idea": "Base en índices (la mitad), más empresas grandes de excelente calidad y dividendos que suben hace años. Una parte chica en oro y Bitcoin.",
              "items": [_fijo(activos, "SPY", 35, "Índice EE. UU."), _fijo(activos, "QQQ", 10, "Tecnología"),
                        _fijo(activos, "VEA", 5, "Países desarrollados")]
                       + _reparto(activos, calidad4, 20, "Empresas de calidad")
                       + _reparto(activos, div3, 15, "Dividendos crecientes")
                       + [_fijo(activos, "GLD", 7, "Oro"), _fijo(activos, "BTC", 6, "Cripto"), _fijo(activos, "ETH", 2, "Cripto")]})
    p.append({"id": "agresivo", "nombre": "Agresivo", "para": "Buscás más rendimiento y bancás caídas fuertes",
              "riesgo": 5, "horizonte": "5 años o más",
              "idea": "Empresas de calidad que crecen rápido, argentinas y cripto. Puede caer 40 % o más en un mal año: solo con plata que no vas a necesitar.",
              "items": [_fijo(activos, "QQQ", 15, "Tecnología"), _fijo(activos, "SMH", 5, "Semiconductores")]
                       + _reparto(activos, crec7, 35, "Crecimiento con calidad")
                       + _reparto(activos, arg3, 15, "Argentinas")
                       + [_fijo(activos, "BTC", 15, "Cripto"), _fijo(activos, "ETH", 7, "Cripto")]
                       + _reparto(activos, alt2, 8, "Cripto")})
    for x in p:
        tot = sum(i["pct"] for i in x["items"])
        if x["items"] and abs(tot - 100) > 0.01:  # ajusta redondeos (o faltantes) en el ítem más grande
            mayor = max(x["items"], key=lambda i: i["pct"])
            mayor["pct"] = round(mayor["pct"] + 100 - tot, 1)
    return p
