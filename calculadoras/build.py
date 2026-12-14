# -*- coding: utf-8 -*-
"""Genera las páginas de calculadoras (una por URL, pensadas para Google), el índice y el sitemap.

Uso: python calculadoras/build.py   → escribe docs/calculadoras/** y docs/sitemap.xml
"""
from __future__ import annotations

import hashlib
import html
import json
from datetime import date
from pathlib import Path

from calcs import C, CATS
GLOBAL = {'interes-compuesto', 'libertad-financiera', 'intereses-cripto', 'rendimiento-real', 'meta-de-ahorro'}

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "docs" / "calculadoras"
BASE = "https://ojoalprecio-ar-nor.github.io/radar-inversiones/"
POR = {c["slug"]: c for c in C}
LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#0E7A4E"/>'
        '<path d="M8 11l8 12 8-12" stroke="#fff" stroke-width="3.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')
ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' "
        "fill='%230E7A4E'/%3E%3Cpath d='M8 11l8 12 8-12' stroke='%23fff' stroke-width='3.4' fill='none' stroke-linecap='round' "
        "stroke-linejoin='round'/%3E%3C/svg%3E")
e = html.escape


FORM = """<div class="cta cta-form" id="anotarme"><span><b>Resumen diario gratis por email</b><br>Cada día hábil a la mañana: qué acciones y ETFs entraron o salieron de oportunidad en el radar de Valora y cómo está el ánimo del mercado.</span>
<form class="anotar" novalidate><input type="email" autocomplete="email" maxlength="200" placeholder="tu@email.com" aria-label="Tu email" required><button>Anotarme gratis</button></form>
<small class="anotar-msg" aria-live="polite">Usamos tu email solo para este envío. Te das de baja con un clic.</small></div>"""


def compartir(titulo, url):
    """Botones para mandar la calculadora por WhatsApp o copiar el enlace."""
    from urllib.parse import quote
    txt = quote(f"{titulo} (gratis): {url}")
    return (f'<div class="compartir"><span>¿Le sirve a alguien más?</span>'
            f'<a class="btn-comp wa" href="https://wa.me/?text={txt}" target="_blank" rel="noopener">Enviar por WhatsApp</a>'
            f'<button type="button" class="btn-comp" data-copiar="{url}">Copiar enlace</button></div>')


def head(title, desc, url, depth, extra=""):
    root = "../" * depth          # hasta la raíz de Valora
    cal = "../" * (depth - 1) or "./"  # hasta /calculadoras/
    return f"""<!doctype html>
<html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)} | Valora</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><meta property="og:locale" content="es_AR">
<meta name="theme-color" content="#FFFFFF"><link rel="icon" href="{ICON}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="{cal}calc.css">{extra}
</head><body>
<header><div class="wrap"><a class="logo" href="{root}">{LOGO}Valora</a>
<nav><a href="{cal}" class="on">Calculadoras</a><a href="{root}">Radar de inversiones</a><a href="{root}#calendario">Dividendos</a></nav></div></header>
"""


def pie():
    return """<footer class="wrap">Calculadoras de Valora · Herramientas de cálculo y seguimiento con datos públicos. No dan recomendaciones de inversión ni asesoramiento financiero, legal ni contable: cada persona decide qué hacer con su dinero.</footer>
</body></html>"""


def campo(f):
    fid, label, val, ayuda = f[:4]
    tipo = f[4] if len(f) > 4 else "num"
    ay = f"<small>{e(ayuda)}</small>" if ayuda else ""
    if tipo == "date":
        inp = f'<input type="date" id="{fid}" value="{e(val)}">'
    elif tipo.startswith("select"):
        ops = ""
        if ":" in tipo:
            ops = "".join(f'<option value="{e(o.split("=")[0])}">{e(o.split("=")[1])}</option>' for o in tipo.split(":", 1)[1].split("|"))
        inp = f'<select id="{fid}">{ops}</select>'
    else:
        inp = f'<input id="{fid}" inputmode="decimal" autocomplete="off" value="{e(val)}">'
    return f'<label for="{fid}">{e(label)}{inp}{ay}</label>'


def pagina(c):
    url = f"{BASE}calculadoras/{c['slug']}/"
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in c["faq"]]}
    app_ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": c["h1"], "url": url, "applicationCategory": "FinanceApplication",
              "operatingSystem": "Web", "inLanguage": "es-AR", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    cat = dict(CATS)[c["cat"]]
    miga_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Valora", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "Calculadoras", "item": f"{BASE}calculadoras/"},
        {"@type": "ListItem", "position": 3, "name": c["h1"], "item": url}]}
    ld = (f'\n<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>'
          f'\n<script type="application/ld+json">{json.dumps(app_ld, ensure_ascii=False)}</script>'
          f'\n<script type="application/ld+json">{json.dumps(miga_ld, ensure_ascii=False)}</script>')
    rel = "".join(f'<a href="../{s}/">{e(POR[s]["h1"])}<small>{e(POR[s]["lead"][:90])}…</small></a>' for s in c["rel"] if s in POR)
    faqs = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in c["faq"])
    return (head(c["title"], c["desc"], url, 2, ld)
            + f"""<main class="wrap">
<div><div class="crumb"><a href="../">Calculadoras</a> › {'' if c['slug'] in GLOBAL else 'Argentina › '}{e(cat)}</div><h1>{e(c['h1'])}</h1><p class="lead">{e(c['lead'])}</p></div>
<section class="card"><div class="calc">{''.join(campo(f) for f in c['fields'])}</div><div class="res" id="res" aria-live="polite"></div>{compartir(c['h1'], url)}</section>
{FORM}
<section class="txt">{c['body']}</section>
<section><h2>Preguntas frecuentes</h2>{faqs}</section>
<div class="cta"><span><b>Llevá el control de tus finanzas</b><br>En Mis Finanzas registrás ingresos, gastos, ahorro y tu portafolio, con límites y gráficos que se actualizan solos.</span><a href="../../app/">Abrir Mis Finanzas</a></div>
<div class="cta"><span><b>Seguí tus inversiones</b><br>Valora muestra valor justo, oportunidades según indicadores y dividendos de más de 500 activos. Es seguimiento, no recomendación.</span><a href="../../">Ver Valora</a></div>
<section><h2>Otras calculadoras</h2><div class="rel">{rel}</div></section>
</main>
<script src="../../sitio.js"></script>
<script src="../calc.js"></script>
<script>
{('window.INIT=async function(){' + c['init'] + '};') if c.get('init') else ''}
window.CALC=function(){{{c['js']}}};
</script>
""" + pie())


def indice():
    url = f"{BASE}calculadoras/"
    tarj = lambda items: '<div class="rel">' + "".join(
        f'<a href="{c["slug"]}/">{e(c["h1"])}<small>{e(c["lead"][:100])}…</small></a>' for c in items) + "</div>"
    grupos = f'<section class="grupo"><h2>Para cualquier país</h2>{tarj([c for c in C if c["slug"] in GLOBAL])}</section>'
    grupos += '<section class="grupo"><h2 style="margin-top:28px">Argentina 🇦🇷</h2><p class="lead" style="margin:0 0 6px">Con datos que se actualizan solos: dólar, inflación del INDEC y tasas de plazo fijo del BCRA.</p></section>'
    for cid, cn in CATS:
        items = [c for c in C if c["cat"] == cid and c["slug"] not in GLOBAL]
        if items:
            grupos += f'<section class="grupo"><h2>{e(cn)}</h2>{tarj(items)}</section>'
    return (head("Calculadoras financieras gratis", "Calculadoras financieras gratis: interés compuesto, libertad financiera, meta de ahorro y rendimiento real para cualquier país, y para Argentina plazo fijo, dólar, inflación, aguinaldo, sueldo neto, cuotas o contado, préstamos, interés compuesto, dividendos y más. Datos actualizados.", url, 1)
            + f"""<main class="wrap"><div><h1>Calculadoras financieras</h1><p class="lead">Gratis y sin registrarte. Las primeras sirven en cualquier país; abajo están las de Argentina, con datos que se actualizan solos.</p></div>
{grupos}
{FORM}
<div class="cta"><span><b>Mis Finanzas</b><br>Control de ingresos, gastos, ahorro, fondo de emergencia y portafolio en un solo lugar.</span><a href="../app/">Abrir Mis Finanzas</a></div>
<div class="cta"><span><b>Valora</b><br>Seguimiento de acciones, CEDEARs, ETFs y cripto: valor justo, oportunidades según indicadores y dividendos.</span><a href="../">Abrir Valora</a></div></main>\n<script src="../sitio.js"></script>\n<script src="calc.js"></script>""" + pie())


def no_encontrada():
    """Página 404 de GitHub Pages: si alguien llega a una dirección vieja o mal escrita, le ofrece las calculadoras."""
    links = "".join(f'<a href="{BASE}calculadoras/{c["slug"]}/">{e(c["h1"])}</a>' for c in C)
    return f"""<!doctype html>
<html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Página no encontrada | Valora</title><meta name="robots" content="noindex">
<link rel="icon" href="{ICON}"><link rel="stylesheet" href="{BASE}calculadoras/calc.css">
</head><body>
<header><div class="wrap"><a class="logo" href="{BASE}">{LOGO}Valora</a>
<nav><a href="{BASE}calculadoras/">Calculadoras</a><a href="{BASE}">Radar de inversiones</a></nav></div></header>
<main class="wrap"><div><h1>No encontramos esta página</h1><p class="lead">Puede que la dirección haya cambiado. Estas son las calculadoras de Valora:</p></div>
<section><div class="rel">{links}</div></section></main>
""" + pie()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    paginas = {}
    for c in C:
        d = OUT / c["slug"]
        d.mkdir(exist_ok=True)
        txt = pagina(c)
        (d / "index.html").write_text(txt, encoding="utf-8")
        paginas[f"{BASE}calculadoras/{c['slug']}/"] = txt
    txt = indice()
    (OUT / "index.html").write_text(txt, encoding="utf-8")
    paginas[f"{BASE}calculadoras/"] = txt
    (RAIZ / "docs" / "404.html").write_text(no_encontrada(), encoding="utf-8")

    # Fecha de última modificación real de cada página: cambia solo si cambió su contenido,
    # así Google confía en el sitemap y vuelve a leer lo que de verdad cambió.
    hoy = date.today().isoformat()
    reg_p = Path(__file__).resolve().parent / "lastmod.json"
    reg = json.loads(reg_p.read_text(encoding="utf-8")) if reg_p.exists() else {}
    for u, txt in paginas.items():
        h = hashlib.sha256(txt.encode("utf-8")).hexdigest()[:16]
        if reg.get(u, {}).get("hash") != h:
            reg[u] = {"hash": h, "fecha": hoy}
    reg_p.write_text(json.dumps(reg, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    urls = [(BASE, hoy)] + [(u, reg[u]["fecha"]) for u in [f"{BASE}calculadoras/"] + [f"{BASE}calculadoras/{c['slug']}/" for c in C]]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"  <url><loc>{u}</loc><lastmod>{f}</lastmod></url>\n" for u, f in urls) + "</urlset>\n"
    (RAIZ / "docs" / "sitemap.xml").write_text(sm, encoding="utf-8")
    print(f"{len(C)} calculadoras generadas")


if __name__ == "__main__":
    main()
