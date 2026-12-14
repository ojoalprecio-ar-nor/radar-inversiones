# -*- coding: utf-8 -*-
"""Arma el post diario "Radar del día" para redes (imagen 1080x1350 + texto), desde docs/data.json.

Uso: python radar/post_social.py [salida]   → escribe docs/social/radar-hoy.png y radar-hoy.txt
No publica nada: deja la imagen y el texto listos para subir a mano (o con otra herramienta).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "docs" / "data.json"
SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "docs" / "social"
TZ = ZoneInfo("America/Argentina/Buenos_Aires")
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
VERDE, VERDE_CLARO, TINTA, GRIS, FONDO, BORDE = "#0E7A4E", "#E5F3EC", "#14201B", "#5D6B65", "#F6F8F7", "#E1E7E4"
TRAMOS = [("#C0392B", "Miedo extremo"), ("#E67E22", "Miedo"), ("#C9B037", "Neutral"), ("#7DB843", "Codicia"), ("#1E8449", "Codicia extrema")]
W, H = 1080, 1350


def fuente(peso: str, tam: int):
    nombres = {"bold": ["Inter-Bold.otf", "DejaVuSans-Bold.ttf"], "semi": ["Inter-SemiBold.otf", "DejaVuSans-Bold.ttf"],
               "reg": ["Inter-Regular.otf", "DejaVuSans.ttf"]}[peso]
    for base in ["/usr/share/fonts/opentype/inter", "/usr/share/fonts/truetype/dejavu"]:
        for n in nombres:
            p = Path(base) / n
            if p.exists():
                return ImageFont.truetype(str(p), tam)
    return ImageFont.load_default(tam)


def nf(v, d=0):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def datos(d: dict):
    activos = d.get("activos", {})
    fecha = datetime.fromisoformat(d["actualizado"]).astimezone(TZ).date()
    hoy = fecha.isoformat()
    sen = [s for s in d.get("senales", []) if s.get("fecha") == hoy and s.get("tipo") == "compra"]
    sen.sort(key=lambda s: -((activos.get(s["tk"]) or {}).get("calidad") or 0))
    ok = [a for a in activos.values() if a.get("estado") not in (None, "sin_datos")]
    acc = [a for a in ok if a.get("clase") != "cripto"]
    cri = [a for a in ok if a.get("clase") == "cripto"]
    return {
        "fecha": fecha, "entraron": sen, "activos": activos,
        "baratas": sum(1 for a in acc if a["estado"] == "barata"), "acc": len(acc),
        "cri_baja": sum(1 for a in cri if a["estado"] == "acumulacion"), "cri": len(cri),
        "fng": d.get("miedo_codicia"),
    }


def corto(n, tope=30):
    """Nombre sin sufijos legales y cortado en una palabra entera."""
    for suf in [", Inc.", " Inc.", " Corporation", " Corp.", " Company", " PLC", " plc", " S.A.", " Ltd."]:
        n = n.replace(suf, "")
    if len(n) <= tope:
        return n
    return n[:tope].rsplit(" ", 1)[0] + "…"


def motivo(s):
    """Primer motivo de la señal, corto (sin la 'zona de compra', que suena a orden)."""
    m = (s.get("detalle") or "").split(". ")[0].strip().rstrip(".")
    return m[:46] + ("…" if len(m) > 46 else "")


def imagen(x: dict, ruta: Path):
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)
    pad = 72
    # Encabezado
    dr.rectangle([0, 0, W, 210], fill=VERDE)
    dr.text((pad, 58), "RADAR DEL DÍA", font=fuente("semi", 30), fill="#CFEADB")
    f = x["fecha"]
    dr.text((pad, 100), f"{DIAS[f.weekday()].capitalize()} {f.day} de {MESES[f.month - 1]}", font=fuente("bold", 58), fill="white")
    dr.text((W - pad, 66), "Valora", font=fuente("bold", 40), fill="white", anchor="ra")
    dr.text((W - pad, 118), "por Ojo al Precio", font=fuente("reg", 26), fill="#CFEADB", anchor="ra")
    y = 262
    # Miedo y Codicia
    if x["fng"]:
        v = max(0, min(100, int(x["fng"]["valor"])))
        dr.text((pad, y), "Ánimo del mercado (Miedo y Codicia)", font=fuente("semi", 30), fill=GRIS)
        dr.text((pad, y + 44), x["fng"]["texto"], font=fuente("bold", 64), fill=TINTA)
        dr.text((W - pad, y + 30), str(v), font=fuente("bold", 110), fill=TINTA, anchor="ra")
        by, bw = y + 160, (W - 2 * pad) / 5
        for i, (c, _) in enumerate(TRAMOS):
            dr.rounded_rectangle([pad + i * bw + (0 if i == 0 else 2), by, pad + (i + 1) * bw - (0 if i == 4 else 2), by + 22], radius=11, fill=c)
        mx = pad + (W - 2 * pad) * v / 100
        dr.polygon([(mx - 16, by - 26), (mx + 16, by - 26), (mx, by - 4)], fill=TINTA)
        dr.text((pad, by + 34), "Miedo extremo", font=fuente("reg", 24), fill=GRIS)
        dr.text((W - pad, by + 34), "Codicia extrema", font=fuente("reg", 24), fill=GRIS, anchor="ra")
        y = by + 100
    # Cifras
    cw = (W - 2 * pad - 24) / 2
    for i, (num, txt, col) in enumerate([(f"{x['baratas']}", f"de {x['acc']} acciones y ETFs\nen zona de oportunidad", VERDE),
                                         (f"{x['cri_baja']}/{x['cri']}", "cripto en zona baja", "#8A5A00")]):
        x0 = pad + i * (cw + 24)
        dr.rounded_rectangle([x0, y, x0 + cw, y + 190], radius=26, fill=FONDO)
        dr.text((x0 + 32, y + 26), num, font=fuente("bold", 76), fill=col)
        dr.multiline_text((x0 + 32, y + 116), txt, font=fuente("reg", 27), fill=GRIS, spacing=4)
    y += 236
    # Entradas de hoy
    ent = x["entraron"][:4]
    n = len(x["entraron"])
    tit = (f"Entraron hoy en zona de oportunidad ({n})" if n > 4 else "Entraron hoy en zona de oportunidad") if ent else "Hoy no hubo entradas nuevas"
    dr.text((pad, y), tit, font=fuente("bold", 38), fill=TINTA)
    y += 64
    for s in ent:
        a = x["activos"].get(s["tk"]) or {}
        dr.rounded_rectangle([pad, y, W - pad, y + 78], radius=18, outline=BORDE, width=2)
        dr.text((pad + 26, y + 20), s["tk"], font=fuente("bold", 34), fill=VERDE)
        nombre = corto(a.get("nombre") or "") + (" · cripto" if a.get("clase") == "cripto" else "")
        dr.text((pad + 200, y + 12), nombre, font=fuente("semi", 26), fill=TINTA)
        dr.text((pad + 200, y + 44), motivo(s), font=fuente("reg", 22), fill=GRIS)
        y += 92
    # Pie
    dr.rectangle([0, H - 150, W, H], fill=VERDE_CLARO)
    dr.text((pad, H - 126), "Resumen gratis cada mañana por email: link en la bio", font=fuente("semi", 30), fill=VERDE)
    dr.text((pad, H - 76), "Seguimiento automático con datos públicos. No es recomendación de inversión.", font=fuente("reg", 23), fill=GRIS)
    im.save(ruta, optimize=True)


def texto(x: dict) -> str:
    f = x["fecha"]
    lin = [f"Radar del día · {DIAS[f.weekday()]} {f.day} de {MESES[f.month - 1]}", ""]
    if x["fng"]:
        lin.append(f"Ánimo del mercado: {x['fng']['texto'].lower()} ({x['fng']['valor']}/100).")
    lin.append(f"{x['baratas']} de {x['acc']} acciones y ETFs que sigue el radar están en zona de oportunidad según sus indicadores.")
    if x["entraron"]:
        tks = ", ".join(s["tk"] + (" (cripto)" if (x["activos"].get(s["tk"]) or {}).get("clase") == "cripto" else "") for s in x["entraron"][:8]) + (f" y {len(x['entraron']) - 8} más" if len(x["entraron"]) > 8 else "")
        lin.append(f"Entraron hoy: {tks}.")
    lin += ["", "Es seguimiento automático con datos públicos, no una recomendación: cada uno decide qué hacer con su plata.",
            "Resumen gratis cada mañana por email: link en la bio.", "", "#inversiones #cedears #acciones #bolsa #finanzaspersonales"]
    return "\n".join(lin)


def main():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    x = datos(d)
    SALIDA.mkdir(parents=True, exist_ok=True)
    imagen(x, SALIDA / "radar-hoy.png")
    (SALIDA / "radar-hoy.txt").write_text(texto(x) + "\n", encoding="utf-8")
    print(f"Post del {x['fecha']} listo en {SALIDA}")


if __name__ == "__main__":
    main()
