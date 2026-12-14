"""Resumen diario por email para los anotados de la lista de espera (tabla lista_espera de Supabase).

Usa solo datos públicos de docs/data.json (nunca la cartera privada). Envía con la API gratuita de Brevo.

Secrets que lee (GitHub → Settings → Secrets and variables → Actions):
    BREVO_API_KEY         clave de API de Brevo
    RESUMEN_REMITENTE     el email verificado en Brevo como remitente
    SUPABASE_SECRET_KEY   clave secreta de Supabase (sb_secret_... o la service_role); solo para leer la lista
    RESUMEN_PRUEBA        (opcional) tu email, para mandar ejemplos

Modos (variable MODO):
    diario   lo usa el radar todos los días. Manda a la lista solo si config.json → resumen_email.enviar_a_lista es true.
    prueba   manda un ejemplo solo a RESUMEN_PRUEBA (o a PRUEBA_A si se pasa).
    vista    no manda nada: guarda la versión web del resumen en docs/resumen/index.html.
Sin las claves, no manda nada y lo explica en el log.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import requests

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "docs" / "data.json"
SITIO_JS = RAIZ / "docs" / "sitio.js"
ENVIADO = RAIZ / "radar" / "resumen_enviado.json"
WEB = RAIZ / "docs" / "resumen" / "index.html"
TZ_AR = timezone(timedelta(hours=-3))
SITIO = "https://ojoalprecio-ar-nor.github.io/radar-inversiones/"
VERDE = "#0E7A4E"
EMAIL_OK = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
DOMINIOS_FALSOS = ("example.com", "example.org", "example.net", ".test", ".invalid", ".example", ".localhost")
MERCADOS = ["^MERV", "^GSPC", "^IXIC", "^DJI", "GC=F"]


def cargar_json(p: Path, defecto):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return defecto



DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]
TINTA, GRIS, BORDE, FONDO, ROJO, VERDE_CLARO = "#13201A", "#5F6B66", "#E3E8E5", "#F2F5F3", "#B3261E", "#E6F4EC"
FUENTE = "-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
TIPS = [
    ("Margen de seguridad", "Es cuánto más barato cotiza algo respecto de su valor justo. Cuanto más grande, más espacio para equivocarse en el cálculo sin perder."),
    ("RSI", "Mide si un precio subió o bajó muy rápido. Debajo de 30 suele indicar que vendieron de más; arriba de 70, que compraron de más."),
    ("Promedio de 200 días", "Es el precio promedio de los últimos 200 días hábiles. Cotizar debajo suele marcar una tendencia bajista o un momento de descuento."),
    ("Comprar de a poco", "Dividir una compra en varias partes a lo largo de semanas baja el riesgo de entrar justo en un pico."),
    ("Miedo y Codicia", "Cuando el índice está muy bajo, muchos venden por miedo. Históricamente, esos momentos coincidieron con precios más bajos que el promedio."),
    ("Dividendo vs. su promedio", "Si una empresa paga hoy un dividendo más alto que su promedio de 5 años, puede ser que su precio esté bajo, o que el pago esté en riesgo. Conviene mirar las dos cosas."),
    ("CEDEARs", "Permiten comprar acciones del exterior en pesos desde un broker argentino. Su precio sigue a la acción y al dólar CCL."),
    ("Diversificar", "Repartir el dinero entre empresas, sectores y tipos de activo hace que un mal resultado no arruine todo el portafolio."),
    ("Valor justo", "Valora lo estima combinando la fórmula de Graham y el flujo de caja descontado. Es una referencia, no un precio exacto."),
    ("Múltiplo de Mayer", "Divide el precio de Bitcoin por su promedio de 200 días. Debajo de 1 históricamente fue zona de acumulación; arriba de 2,4, de euforia."),
]


def nf(v, dec=2):
    return f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def usd(v):
    return "US$ " + nf(v)


def pct(v, dec=2):
    return f"{'+' if v > 0 else ''}{nf(v, dec)} %"


def flecha(v):
    color = VERDE if v >= 0 else ROJO
    return f'<span style="color:{color};font-weight:600">{"▲" if v >= 0 else "▼"} {pct(v)}</span>'


def corto(nombre, n=34):
    nombre = (nombre or "").strip()
    return nombre if len(nombre) <= n else nombre[:n - 1].rstrip() + "…"


def url_sitio():
    repo = os.getenv("GITHUB_REPOSITORY")
    if repo and "/" in repo:
        dueno, nombre = repo.split("/", 1)
        return f"https://{dueno.lower()}.github.io/{nombre}/"
    return SITIO


def supabase_url():
    if os.getenv("SUPABASE_URL"):
        return os.environ["SUPABASE_URL"].rstrip("/")
    m = re.search(r'supabaseUrl:\s*"([^"]+)"', SITIO_JS.read_text(encoding="utf-8"))
    return m.group(1).rstrip("/") if m else None


def animo(valor):
    if valor <= 25:
        return "Hay mucho miedo en el mercado. Históricamente, estos períodos coincidieron con precios bajos."
    if valor <= 45:
        return "El mercado está con miedo: suelen aparecer más oportunidades."
    if valor <= 55:
        return "El mercado está tranquilo."
    if valor <= 75:
        return "Hay optimismo en el mercado."
    return "Hay euforia: históricamente, los precios están altos."


def armar(d: dict) -> tuple[str, str, str]:
    """Devuelve (asunto, html, texto). El enlace de baja queda como {{BAJA}} para cambiarlo por persona."""
    e = html.escape
    activos = d.get("activos", {})
    act = list(activos.values())
    fecha = datetime.fromisoformat(d["actualizado"]).astimezone(TZ_AR).date()
    hoy = fecha.isoformat()
    sen = [s for s in d.get("senales", []) if s.get("fecha") == hoy]
    entraron = sorted([s for s in sen if s.get("tipo") == "compra"],
                      key=lambda s: -((activos.get(s["tk"]) or {}).get("calidad") or 0))
    salieron = [s for s in sen if s.get("tipo") != "compra"]
    ok = [a for a in act if a.get("estado") not in (None, "sin_datos")]
    acc = [a for a in ok if a.get("clase") != "cripto"]
    cri = [a for a in ok if a.get("clase") == "cripto"]
    baratas = sorted([a for a in acc if a["estado"] == "barata"],
                     key=lambda a: (-(a.get("calidad") or 0), -(a.get("margen") if a.get("margen") is not None else -99)))
    cri_baja = sorted([a for a in cri if a["estado"] == "acumulacion"], key=lambda a: a.get("rank") or 99)
    fng = d.get("miedo_codicia")
    mer = {m["tk"]: m for m in d.get("mercados", [])}
    sitio = url_sitio()
    dia = fecha.strftime("%d/%m")
    fecha_larga = f"{DIAS[fecha.weekday()].capitalize()} {fecha.day} de {MESES[fecha.month - 1]}"

    # Asunto y titular
    n = len(entraron)
    if n:
        asunto = f"🟢 {n} {'nueva oportunidad' if n == 1 else 'nuevas oportunidades'} hoy · Radar Valora {dia}"
        titular = f"{n} {'activo entró' if n == 1 else 'activos entraron'} hoy en zona de oportunidad"
    else:
        asunto = f"Radar Valora {dia}: {len(baratas)} acciones y ETFs en zona de oportunidad"
        titular = "Hoy no hubo entradas nuevas en zona de oportunidad"
    if fng and fng["valor"] <= 25:
        bajada = f"Con {fng['texto'].lower()} en el mercado ({fng['valor']}/100), el radar encuentra más precios bajos que lo habitual."
    elif fng:
        bajada = f"Ánimo del mercado: {fng['texto'].lower()} ({fng['valor']}/100). Esto es lo que cambió hoy."
    else:
        bajada = "Esto es lo que cambió hoy en el radar."
    previa = f"{titular}. {len(baratas)} en total, más el ánimo del mercado y cripto."

    T = [f"VALORA · RADAR DIARIO · {fecha_larga}", "", titular + ".", bajada, ""]
    B = []  # bloques de HTML

    def seccion(titulo, sub=""):
        s = f'<p style="margin:0;font-size:12px;letter-spacing:1.2px;text-transform:uppercase;color:{VERDE};font-weight:700">{e(titulo)}</p>'
        if sub:
            s += f'<p style="margin:4px 0 0;font-size:13px;color:{GRIS}">{sub}</p>'
        return f'<tr><td style="padding:30px 28px 12px">{s}</td></tr>'

    def fila(contenido, pad="0 28px"):
        return f'<tr><td style="padding:{pad}">{contenido}</td></tr>'

    # Cifras del día
    def cifra(num, txt, color):
        return (f'<td width="33%" valign="top" style="padding:4px"><table role="presentation" width="100%" style="background:{FONDO};border-radius:12px">'
                f'<tr><td style="padding:14px 12px"><p style="margin:0;font-size:28px;font-weight:800;color:{color};line-height:1">{num}</p>'
                f'<p style="margin:6px 0 0;font-size:12px;color:{GRIS};line-height:1.3">{txt}</p></td></tr></table></td>')
    B.append(fila('<table role="presentation" width="100%" style="border-collapse:collapse;margin-top:-4px"><tr>'
                  + cifra(n, "entraron hoy en oportunidad", VERDE)
                  + cifra(len(baratas), f"en oportunidad de {len(acc)} analizadas", TINTA)
                  + cifra(f"{len(cri_baja)}/{len(cri)}" if cri else "—", "cripto en zona baja", "#8A5A00")
                  + "</tr></table>", "22px 24px 0"))
    T += [f"- {n} entraron hoy en zona de oportunidad", f"- {len(baratas)} de {len(acc)} acciones y ETFs en oportunidad",
          f"- {len(cri_baja)} de {len(cri)} cripto en zona baja", ""]

    # Termómetro de Miedo y Codicia
    if fng:
        v = max(0, min(100, int(fng["valor"])))
        tramos = [("#C0392B", "Miedo extremo"), ("#E67E22", "Miedo"), ("#C9B037", "Neutral"), ("#7DB843", "Codicia"), ("#1E8449", "Codicia extrema")]
        barra = "".join(f'<td width="20%" style="background:{c};height:10px;font-size:0;line-height:0{";border-radius:6px 0 0 6px" if i == 0 else ";border-radius:0 6px 6px 0" if i == 4 else ""}">&nbsp;</td>'
                        for i, (c, _) in enumerate(tramos))
        izq = max(1, min(97, v))
        marca = (f'<table role="presentation" width="100%" style="border-collapse:collapse"><tr><td width="{izq}%" style="font-size:0">&nbsp;</td>'
                 f'<td style="font-size:14px;line-height:14px;color:{TINTA}">▼</td></tr></table>')
        B.append(seccion("Ánimo del mercado"))
        B.append(fila(f'<table role="presentation" width="100%" style="border:1px solid {BORDE};border-radius:14px"><tr><td style="padding:18px">'
                      f'<table role="presentation" width="100%"><tr><td><p style="margin:0;font-size:13px;color:{GRIS}">Índice de Miedo y Codicia</p>'
                      f'<p style="margin:2px 0 0;font-size:22px;font-weight:800;color:{TINTA}">{e(fng["texto"])}</p></td>'
                      f'<td align="right" style="font-size:38px;font-weight:800;color:{TINTA}">{v}</td></tr></table>'
                      f'<div style="margin-top:12px">{marca}</div><table role="presentation" width="100%" style="border-collapse:collapse"><tr>{barra}</tr></table>'
                      f'<table role="presentation" width="100%" style="margin-top:4px"><tr><td style="font-size:11px;color:{GRIS}">Miedo extremo</td><td align="right" style="font-size:11px;color:{GRIS}">Codicia extrema</td></tr></table>'
                      f'<p style="margin:12px 0 0;font-size:14px;color:{TINTA}">{e(animo(v))}</p></td></tr></table>'))
        T += ["ÁNIMO DEL MERCADO", f"Miedo y Codicia: {v}/100 ({fng['texto']}). {animo(v)}", ""]

    # Mercados
    tiles = []
    # Con la fuente paga, los índices llegan como ETF (SPY...) y la tasa como DGS10.
    lista = ["SPY", "QQQ", "DIA", "GLD", "DGS10"] if "SPY" in mer else ["^GSPC", "^IXIC", "^DJI", "GC=F", "^TNX"]
    for tk in lista:
        m = mer.get(tk)
        if m and m.get("valor") is not None and m.get("ch") is not None:
            tasa = tk in ("^TNX", "DGS10")
            val = nf(m["valor"], 2) + " %" if tasa else nf(m["valor"], 0 if m["valor"] > 1000 else 2)
            nombre = "Tasa 10 años EE.UU." if tasa else m["nombre"]
            tiles.append((nombre, val, flecha(m["ch"])))
            T.append(f'{nombre}: {val} ({pct(m["ch"])})')
    if d.get("mep"):
        tiles.append(("Dólar MEP", "$ " + nf(d["mep"], 0), f'<span style="color:{GRIS}">en pesos</span>'))
        T.append(f"Dólar MEP: $ {nf(d['mep'], 0)}")
    if tiles:
        B.append(seccion("Mercados"))
        celdas = [f'<td width="50%" style="padding:4px"><table role="presentation" width="100%" style="border:1px solid {BORDE};border-radius:12px"><tr><td style="padding:12px 14px">'
                  f'<p style="margin:0;font-size:12px;color:{GRIS}">{e(a)}</p><p style="margin:3px 0 0;font-size:18px;font-weight:700;color:{TINTA}">{b}</p>'
                  f'<p style="margin:2px 0 0;font-size:13px">{c}</p></td></tr></table></td>' for a, b, c in tiles]
        filas = "".join("<tr>" + "".join(celdas[i:i + 2]) + ("<td></td>" if len(celdas[i:i + 2]) == 1 else "") + "</tr>" for i in range(0, len(celdas), 2))
        B.append(fila(f'<table role="presentation" width="100%" style="border-collapse:collapse">{filas}</table>', "0 24px"))
        T.append("")

    # Nuevas oportunidades
    def chip(t, fondo=VERDE_CLARO, color=VERDE):
        return f'<span style="display:inline-block;background:{fondo};color:{color};font-size:12px;font-weight:600;padding:4px 9px;border-radius:999px;margin:6px 6px 0 0">{e(t)}</span>'

    if entraron:
        B.append(seccion("Nuevas oportunidades de hoy", "Entraron hoy en zona de oportunidad. Ordenadas por calidad de la empresa."))
        T.append("NUEVAS OPORTUNIDADES DE HOY")
        for s in entraron[:6]:
            a = activos.get(s["tk"]) or {}
            motivos = "".join(chip(x.strip().rstrip(".")) for x in s.get("detalle", "").split(". ") if x.strip())
            precio = f'<p style="margin:0;font-size:16px;font-weight:700;color:{TINTA}">{usd(a["precio"])}</p>' if a.get("precio") else ""
            var = f'<p style="margin:2px 0 0;font-size:12px">{flecha(a["ch24"])}</p>' if a.get("ch24") is not None else ""
            zona = (f'<p style="margin:12px 0 0;font-size:13px;color:{TINTA};background:{FONDO};border-radius:8px;padding:8px 10px">'
                    f'<b>Zona de compra:</b> {e(s["zona"].replace("Comprar de a poco hasta ", "de a poco hasta "))}</p>') if s.get("zona") else ""
            B.append(fila(
                f'<table role="presentation" width="100%" style="border:1px solid {BORDE};border-radius:14px;margin-bottom:10px"><tr><td style="padding:16px">'
                f'<table role="presentation" width="100%"><tr>'
                f'<td width="52" valign="top"><div style="width:44px;height:44px;border-radius:12px;background:{VERDE};color:#fff;font-weight:800;font-size:12px;line-height:44px;text-align:center">{e(s["tk"].replace(".BA", "")[:5])}</div></td>'
                f'<td valign="top" style="padding-left:6px"><p style="margin:0;font-size:16px;font-weight:700;color:{TINTA}">{e(s["tk"])}</p>'
                f'<p style="margin:2px 0 0;font-size:13px;color:{GRIS}">{e(corto(a.get("nombre"), 30))}</p></td>'
                f'<td align="right" valign="top">{precio}{var}</td></tr></table>'
                f'<div>{motivos}</div>{zona}'
                f'<p style="margin:12px 0 0"><a href="{sitio}#{quote(s["tk"])}" style="color:{VERDE};font-weight:700;font-size:14px;text-decoration:none">Ver el análisis completo →</a></p>'
                f'</td></tr></table>'))
            T.append(f'- {s["tk"]} ({corto(a.get("nombre"))}): {s.get("detalle", "")}' + (f' {s["zona"]}' if s.get("zona") else ""))
        if len(entraron) > 6:
            otros = ", ".join(s["tk"] for s in entraron[6:])
            B.append(fila(f'<p style="margin:2px 0 0;font-size:13px;color:{GRIS}">También entraron: {e(otros)}.</p>'))
            T.append(f"También entraron: {otros}.")
        T.append("")

    # Ranking
    if baratas:
        B.append(seccion("Ranking del radar", "Las 5 mejores oportunidades por calidad y descuento."))
        T.append("RANKING DEL RADAR")
        filas = []
        for i, a in enumerate(baratas[:5], 1):
            cal = int(a.get("calidad") or 0)
            m = a.get("margen")
            desc = f"-{nf(m, 0)} %" if m is not None and m > 0 else "—"
            filas.append(
                f'<tr><td style="padding:12px 0;border-bottom:1px solid {BORDE};width:28px;font-size:15px;font-weight:800;color:{GRIS}">{i}</td>'
                f'<td style="padding:12px 6px;border-bottom:1px solid {BORDE}"><a href="{sitio}#{quote(a["tk"])}" style="color:{TINTA};font-weight:700;text-decoration:none;font-size:15px">{e(a["tk"])}</a>'
                f'<br><span style="font-size:12px;color:{GRIS}">{e(corto(a.get("nombre"), 26))}</span>'
                f'<table role="presentation" width="110" style="border-collapse:collapse;margin-top:6px"><tr><td width="{max(cal, 2)}%" style="background:{VERDE};height:4px;font-size:0;border-radius:4px">&nbsp;</td><td style="background:{BORDE};height:4px;font-size:0">&nbsp;</td></tr></table>'
                f'<span style="font-size:11px;color:{GRIS}">Calidad {cal}/100</span></td>'
                f'<td align="right" style="padding:12px 0;border-bottom:1px solid {BORDE};white-space:nowrap"><span style="font-size:14px;font-weight:700;color:{TINTA}">{usd(a["precio"])}</span><br>'
                f'<span style="display:inline-block;margin-top:4px;background:{VERDE_CLARO};color:{VERDE};font-size:12px;font-weight:700;padding:3px 8px;border-radius:999px">{desc} vs. valor justo</span></td></tr>')
            T.append(f'{i}. {a["tk"]} ({corto(a.get("nombre"))}): {usd(a["precio"])}, {desc} vs. valor justo, calidad {cal}/100')
        B.append(fila(f'<table role="presentation" width="100%" style="border-collapse:collapse">{"".join(filas)}</table>'))
        T.append("")

    # Salieron
    if salieron:
        B.append(seccion("Salieron de oportunidad"))
        T.append("SALIERON DE OPORTUNIDAD")
        items = "".join(f'<p style="margin:0 0 8px;font-size:14px;color:{TINTA}"><b>{e(s["tk"])}</b> <span style="color:{GRIS}">· {e(s.get("detalle", ""))}</span></p>' for s in salieron[:8])
        B.append(fila(items))
        T += [f'- {s["tk"]}: {s.get("detalle", "")}' for s in salieron[:8]] + [""]

    # Cripto
    btc = activos.get("BTC")
    if cri:
        B.append(seccion("Cripto"))
        T.append("CRIPTO")
        if btc and btc.get("precio"):
            est = {"acumulacion": "Zona baja", "euforia": "Euforia", "neutral": "Neutral"}.get(btc.get("estado"), "—")
            datos = []
            if btc.get("ch7") is not None:
                datos.append(("7 días", pct(btc["ch7"], 1)))
            if btc.get("mayer") is not None:
                datos.append(("Mayer", nf(btc["mayer"], 2)))
            if btc.get("caida_ath") is not None:
                datos.append(("Desde el máximo", pct(btc["caida_ath"], 0)))
            celdas = "".join(f'<td style="padding-right:16px"><p style="margin:0;font-size:11px;color:#C9D3CE">{e(k)}</p><p style="margin:2px 0 0;font-size:14px;font-weight:700;color:#fff">{e(v)}</p></td>' for k, v in datos)
            var = f' <span style="font-size:13px;color:{"#7EE2A8" if (btc.get("ch24") or 0) >= 0 else "#FF9A8F"}">{pct(btc["ch24"])} hoy</span>' if btc.get("ch24") is not None else ""
            B.append(fila(f'<table role="presentation" width="100%" style="background:{TINTA};border-radius:14px"><tr><td style="padding:18px">'
                          f'<table role="presentation" width="100%"><tr><td><p style="margin:0;font-size:13px;color:#C9D3CE">Bitcoin</p>'
                          f'<p style="margin:2px 0 0;font-size:24px;font-weight:800;color:#fff">{usd(btc["precio"])}{var}</p></td>'
                          f'<td align="right" valign="top"><span style="display:inline-block;background:#F5B700;color:{TINTA};font-size:12px;font-weight:800;padding:5px 10px;border-radius:999px">{e(est)}</span></td></tr></table>'
                          f'<table role="presentation" style="margin-top:12px"><tr>{celdas}</tr></table></td></tr></table>'))
            T.append(f"Bitcoin: {usd(btc['precio'])} · {est} · " + " · ".join(f"{k} {v}" for k, v in datos))
        if cri_baja:
            fichas = "".join(chip(a["tk"], "#FFF4D6", "#8A5A00") for a in cri_baja[:12])
            mas = f' <span style="font-size:12px;color:{GRIS}">y {len(cri_baja) - 12} más</span>' if len(cri_baja) > 12 else ""
            B.append(fila(f'<p style="margin:14px 0 0;font-size:14px;color:{TINTA}"><b>{len(cri_baja)} de {len(cri)}</b> en zona baja:</p><div>{fichas}{mas}</div>'))
            T.append(f"{len(cri_baja)} de {len(cri)} en zona baja: " + ", ".join(a["tk"] for a in cri_baja[:12]))
        T.append("")

    # Para aprender
    tit, tip = TIPS[fecha.toordinal() % len(TIPS)]
    B.append(fila(f'<table role="presentation" width="100%" style="background:#FFF8E6;border-radius:14px"><tr><td style="padding:16px 18px">'
                  f'<p style="margin:0;font-size:12px;letter-spacing:1.2px;text-transform:uppercase;color:#8A5A00;font-weight:700">💡 Para aprender · {e(tit)}</p>'
                  f'<p style="margin:6px 0 0;font-size:14px;color:{TINTA}">{e(tip)}</p></td></tr></table>', "30px 28px 0"))
    T += [f"PARA APRENDER · {tit}", tip, ""]

    # Llamado a la acción y Premium
    B.append(fila(f'<table role="presentation" width="100%"><tr><td align="center">'
                  f'<a href="{sitio}" style="display:inline-block;background:{VERDE};color:#fff;text-decoration:none;font-weight:700;font-size:16px;padding:15px 28px;border-radius:12px">Ver el radar completo</a>'
                  f'<p style="margin:12px 0 0;font-size:13px"><a href="{sitio}calculadoras/" style="color:{VERDE};text-decoration:none;font-weight:600">Calculadoras gratis</a>'
                  f' <span style="color:{BORDE}">|</span> <a href="{sitio}#portafolios" style="color:{VERDE};text-decoration:none;font-weight:600">Portafolios modelo</a></p>'
                  f'</td></tr></table>', "30px 28px 0"))
    B.append(fila(f'<table role="presentation" width="100%" style="border:2px dashed {VERDE};border-radius:14px"><tr><td style="padding:16px 18px">'
                  f'<p style="margin:0;font-size:15px;font-weight:800;color:{TINTA}">Próximamente: Valora Premium</p>'
                  f'<p style="margin:4px 0 0;font-size:14px;color:{GRIS}">Avisos solo de las acciones, CEDEARs y cripto que vos seguís: cuando entran o salen de oportunidad y cuando cambia su dividendo.</p>'
                  f'<p style="margin:10px 0 0"><a href="{sitio}#premium" style="color:{VERDE};font-weight:700;font-size:14px;text-decoration:none">Quiero enterarme cuando abra →</a></p>'
                  f'</td></tr></table>', "24px 28px 0"))
    T += [f"Ver el radar completo: {sitio}", f"Valora Premium, próximamente: {sitio}#premium", ""]

    pie = ("Guía orientativa con datos públicos. No es asesoramiento financiero: cada persona decide qué hacer con su dinero. "
           "Te llega porque te anotaste al resumen gratis en Valora.")
    # Atribuciones que piden los proveedores de datos con licencia (Twelve Data, CoinGecko, alternative.me).
    atrib = [x for x in ((d.get("fuentes") or {}).get("atribuciones") or []) if str(x.get("url", "")).startswith("https://")]
    pie_html = e(pie) + ("<br>" + " · ".join(f'<a href="{e(x["url"])}" style="color:{GRIS}">{e(x["texto"])}</a>' for x in atrib) if atrib else "")
    cuerpo = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><title>{e(asunto)}</title></head>
<body style="margin:0;padding:0;background:#E9EEEB;font-family:{FUENTE};color:{TINTA};line-height:1.45">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{e(previa)}</div>
<table role="presentation" width="100%" style="background:#E9EEEB"><tr><td align="center" style="padding:18px 8px">
<table role="presentation" width="100%" style="max-width:600px;background:#fff;border-radius:18px;overflow:hidden;border-collapse:separate">
<tr><td style="background:{VERDE};background-image:linear-gradient(135deg,#0E7A4E,#0A5C3B);padding:22px 28px 26px">
<table role="presentation" width="100%"><tr>
<td><table role="presentation"><tr><td style="width:34px;height:34px;background:#fff;border-radius:9px;text-align:center;font-weight:900;font-size:19px;color:{VERDE};line-height:34px">V</td>
<td style="padding-left:10px;font-size:20px;font-weight:800;color:#fff;letter-spacing:.3px">Valora</td></tr></table></td>
<td align="right" style="font-size:12px;color:#CFEBDD;font-weight:600;letter-spacing:1px;text-transform:uppercase">Radar diario</td></tr></table>
<p style="margin:22px 0 0;font-size:13px;color:#CFEBDD;font-weight:600">{e(fecha_larga)}</p>
<p style="margin:6px 0 0;font-size:26px;line-height:1.2;font-weight:800;color:#fff">{e(titular)}</p>
<p style="margin:10px 0 0;font-size:15px;color:#E3F3EA">{e(bajada)}</p>
</td></tr>
{''.join(B)}
<tr><td style="padding:30px 28px 26px"><p style="margin:0;padding-top:18px;border-top:1px solid {BORDE};font-size:12px;color:{GRIS}">{pie_html}<br><br>
<a href="{{{{BAJA}}}}" style="color:{GRIS}">Darme de baja</a> · <a href="{sitio}" style="color:{GRIS}">Valora</a></p></td></tr>
</table></td></tr></table></body></html>"""
    T += [pie] + [f'{x["texto"]}: {x["url"]}' for x in atrib] + ["Darme de baja: {{BAJA}}"]
    return asunto, cuerpo, "\n".join(T)


# ---------- Lista ----------

def leer_lista(url: str, clave: str):
    """Devuelve [(email, token_baja)] de quienes quieren el resumen. Por email cuenta la anotación más nueva."""
    h = {"apikey": clave}
    if clave.startswith("eyJ"):  # clave service_role vieja (JWT)
        h["Authorization"] = f"Bearer {clave}"
    r = requests.get(f"{url}/rest/v1/lista_espera", headers=h, timeout=30,
                     params={"select": "email,creado,resumen,baja,token_baja", "order": "creado.asc"})
    if r.status_code == 400 and ("token_baja" in r.text or "baja" in r.text):
        print("Falta correr el SQL de la baja del README en Supabase (columnas token_baja y baja). No se envía nada.")
        return None
    if not r.ok:
        print("Supabase respondió", r.status_code, r.text[:200], "— no se envía nada.")
        return None
    ultimo = {}
    for f in r.json():
        ultimo[(f.get("email") or "").strip().lower()] = f
    lista = []
    for email, f in ultimo.items():
        if not f.get("resumen") or f.get("baja") or not EMAIL_OK.match(email):
            continue
        if email.endswith(DOMINIOS_FALSOS):
            continue
        lista.append((email, f["token_baja"]))
    return lista


# ---------- Envío ----------

def enviar(clave, remitente, para, asunto, cuerpo, texto, baja):
    datos = {
        "sender": {"name": "Valora", "email": remitente},
        "to": [{"email": para}],
        "subject": asunto,
        "htmlContent": cuerpo.replace("{{BAJA}}", html.escape(baja)),
        "textContent": texto.replace("{{BAJA}}", baja),
        "headers": {"List-Unsubscribe": f"<{baja}>"},
        "tags": ["resumen-diario"],
    }
    for intento in range(3):
        try:
            r = requests.post("https://api.brevo.com/v3/smtp/email", json=datos, timeout=30,
                              headers={"api-key": clave, "accept": "application/json"})
        except Exception as ex:  # noqa: BLE001
            print("Error de conexión con Brevo:", ex)
            time.sleep(3)
            continue
        if r.status_code == 429:
            time.sleep(5 * (intento + 1))
            continue
        if not r.ok:
            print("Brevo respondió", r.status_code, r.text[:200])
        return r.ok
    return False


def main():
    modo = os.getenv("MODO", "diario")
    d = cargar_json(DATA, None)
    if not d or not d.get("actualizado"):
        print("No hay datos del radar.")
        return
    hoy = datetime.now(TZ_AR).date().isoformat()
    asunto, cuerpo, texto = armar(d)
    sitio = url_sitio()

    if modo == "vista":
        # Versión web del último resumen (docs/resumen/): sirve de ejemplo y para quien quiera verlo sin anotarse.
        web = (cuerpo.replace('<meta name="viewport"', '<meta name="robots" content="noindex"><meta name="viewport"')
               .replace('href="{{BAJA}}" style="color:#5F6B66">Darme de baja', f'href="{sitio}#premium" style="color:#0E7A4E;font-weight:700">Recibirlo gratis por email')
               .replace("Te llega porque te anotaste al resumen gratis en Valora.", "Así se ve el resumen diario por email."))
        WEB.parent.mkdir(parents=True, exist_ok=True)
        WEB.write_text(web, encoding="utf-8")
        print("Asunto:", asunto, "\n\n" + texto.replace("{{BAJA}}", sitio + "baja/?t=ejemplo"))
        return

    if modo == "lista":
        # Solo cuenta a quiénes les llegaría el resumen. No envía nada ni muestra emails (el log es público).
        url, sb = supabase_url(), os.getenv("SUPABASE_SECRET_KEY", "").strip()
        if not url or not sb:
            print("Falta el secret SUPABASE_SECRET_KEY.")
            sys.exit(1)
        lista = leer_lista(url, sb)
        if lista is None:
            sys.exit(1)
        print(f"La lista se lee bien: hoy el resumen le llegaría a {len(lista)} anotados.")
        return

    clave, remitente = os.getenv("BREVO_API_KEY", "").strip(), os.getenv("RESUMEN_REMITENTE", "").strip()
    if not clave or not remitente:
        print("Resumen por email: faltan los secrets BREVO_API_KEY y RESUMEN_REMITENTE. No se envía nada.")
        if modo == "prueba":
            sys.exit(1)
        return

    if modo == "prueba":
        para = (os.getenv("PRUEBA_A") or os.getenv("RESUMEN_PRUEBA") or "").strip()
        if not EMAIL_OK.match(para):
            print("Para la prueba falta el secret RESUMEN_PRUEBA con tu email. No se envía nada.")
            sys.exit(1)
        ok = enviar(clave, remitente, para, "[Prueba] " + asunto, cuerpo, texto, sitio + "baja/?t=prueba")
        print("Prueba enviada." if ok else "La prueba no se pudo enviar.")
        if not ok:
            sys.exit(1)
        return

    # Modo diario
    cfg = cargar_json(RAIZ / "config.json", {}).get("resumen_email", {})
    if not cfg.get("enviar_a_lista"):
        print("Resumen por email: el envío a la lista está apagado (config.json → resumen_email.enviar_a_lista).")
        return
    if d["actualizado"][:10] != hoy:
        print("El radar no se actualizó hoy: no se manda resumen.")
        return
    if cargar_json(ENVIADO, {}).get("fecha") == hoy:
        print("El resumen de hoy ya se envió.")
        return
    url, sb = supabase_url(), os.getenv("SUPABASE_SECRET_KEY", "").strip()
    if not url or not sb:
        print("Resumen por email: falta el secret SUPABASE_SECRET_KEY. No se envía nada.")
        return
    lista = leer_lista(url, sb)
    if lista is None:
        return
    tope = int(cfg.get("maximo_diario", 290))
    if len(lista) > tope:
        print(f"Hay {len(lista)} anotados y el plan gratis de Brevo permite unos 300 por día: hoy se envía a los primeros {tope}.")
        lista = lista[:tope]
    ok = sum(enviar(clave, remitente, email, asunto, cuerpo, texto, f"{sitio}baja/?t={token}") for email, token in lista)
    print(f"Resumen enviado a {ok} de {len(lista)} anotados.")
    if ok:
        ENVIADO.write_text(json.dumps({"fecha": hoy}) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
