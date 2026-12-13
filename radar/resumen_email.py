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


def nf(v, dec=2):
    return f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def usd(v):
    return "US$ " + nf(v)


def pct(v):
    color = VERDE if v >= 0 else "#B3261E"
    return f'<span style="color:{color}">{"+" if v > 0 else ""}{nf(v)} %</span>'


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


# ---------- Contenido ----------

def armar(d: dict) -> tuple[str, str, str]:
    """Devuelve (asunto, html, texto). El enlace de baja queda como {{BAJA}} para cambiarlo por persona."""
    act = list(d.get("activos", {}).values())
    fecha = datetime.fromisoformat(d["actualizado"]).astimezone(TZ_AR).date()
    hoy = fecha.isoformat()
    sen = [s for s in d.get("senales", []) if s.get("fecha") == hoy]
    entraron = [s for s in sen if s.get("tipo") == "compra"]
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

    if entraron:
        asunto = f"Valora · {dia}: {len(entraron)} {'entró' if len(entraron) == 1 else 'entraron'} en zona de oportunidad"
    else:
        asunto = f"Valora · {dia}: {len(baratas)} acciones y ETFs en zona de oportunidad"

    e = html.escape
    bloques, texto = [], [asunto, ""]

    def h2(t):
        return f'<h2 style="font-size:17px;margin:26px 0 8px;color:#111">{t}</h2>'

    # Mercados y ánimo
    fila = []
    for tk in MERCADOS:
        m = mer.get(tk)
        if m and m.get("valor") is not None and m.get("ch") is not None:
            fila.append(f'<td style="padding:6px 10px;border:1px solid #e5e7eb;border-radius:8px;font-size:13px">'
                        f'{e(m["nombre"])}<br><b>{nf(m["valor"], 0 if m["valor"] > 1000 else 2)}</b> {pct(m["ch"])}</td>')
            texto.append(f'{m["nombre"]}: {nf(m["valor"], 0 if m["valor"] > 1000 else 2)} ({"+" if m["ch"] > 0 else ""}{nf(m["ch"])} %)')
    if fila:
        bloques.append('<table role="presentation" cellspacing="6" style="border-collapse:separate;margin:0 -6px"><tr>'
                       + "".join(fila[:3]) + "</tr>" + (f"<tr>{''.join(fila[3:])}</tr>" if len(fila) > 3 else "") + "</table>")
    extra = []
    if d.get("mep"):
        extra.append(f"Dólar MEP $ {nf(d['mep'], 0)}")
    if fng:
        extra.append(f"Miedo y Codicia: {fng['valor']} ({e(fng['texto'])})")
    if extra:
        bloques.append(f'<p style="margin:10px 0 0;color:#444;font-size:14px">{" · ".join(extra)}</p>')
        texto.append(" · ".join(extra))
    texto.append("")

    def lista(senales):
        out = []
        for s in senales[:8]:
            z = f'<br><span style="color:#555;font-size:13px">{e(s["zona"])}</span>' if s.get("zona") else ""
            out.append(f'<li style="margin:0 0 10px"><a href="{sitio}#{quote(s["tk"])}" style="color:#111;font-weight:600">{e(s["titulo"])}</a>'
                       f'<br><span style="font-size:14px">{e(s["detalle"])}</span>{z}</li>')
            texto.append(f'- {s["titulo"]}. {s["detalle"]}' + (f' {s["zona"]}' if s.get("zona") else ""))
        if len(senales) > 8:
            out.append(f'<li>Y {len(senales) - 8} más en el radar.</li>')
            texto.append(f"Y {len(senales) - 8} más en el radar.")
        return '<ul style="padding-left:18px;margin:0">' + "".join(out) + "</ul>"

    if entraron:
        bloques.append(h2("Entraron hoy en zona de oportunidad"))
        texto.append("ENTRARON HOY EN ZONA DE OPORTUNIDAD")
        bloques.append(lista(entraron))
        texto.append("")
    if salieron:
        bloques.append(h2("Salieron o cambiaron"))
        texto.append("SALIERON O CAMBIARON")
        bloques.append(lista(salieron))
        texto.append("")
    if not sen:
        bloques.append('<p style="margin:22px 0 0;font-size:14px">Hoy no hubo cambios: ninguna acción entró ni salió de zona de oportunidad.</p>')
        texto += ["Hoy no hubo cambios: ninguna acción entró ni salió de zona de oportunidad.", ""]

    if baratas:
        bloques.append(h2("Las mejores oportunidades del radar"))
        texto.append("LAS MEJORES OPORTUNIDADES DEL RADAR")
        filas = []
        for a in baratas[:5]:
            m = f'{nf(a["margen"], 0)} % debajo' if a.get("margen") is not None and a["margen"] > 0 else "—"
            filas.append(f'<tr><td style="padding:6px 8px 6px 0;border-bottom:1px solid #eee"><a href="{sitio}#{quote(a["tk"])}" style="color:#111;font-weight:600">{e(a["tk"])}</a>'
                         f'<br><span style="font-size:12px;color:#666">{e(corto(a.get("nombre")))}</span></td>'
                         f'<td style="padding:6px 8px;border-bottom:1px solid #eee;text-align:right;white-space:nowrap">{usd(a["precio"])}</td>'
                         f'<td style="padding:6px 0 6px 8px;border-bottom:1px solid #eee;text-align:right;white-space:nowrap;color:{VERDE}">{m}</td></tr>')
            texto.append(f'- {a["tk"]} ({corto(a.get("nombre"))}): {usd(a["precio"])}, {m} de su valor justo')
        bloques.append('<table role="presentation" style="width:100%;border-collapse:collapse;font-size:14px">'
                       '<tr><th align="left" style="font-size:12px;color:#666;font-weight:500;padding-bottom:4px">Activo</th>'
                       '<th align="right" style="font-size:12px;color:#666;font-weight:500">Precio</th>'
                       '<th align="right" style="font-size:12px;color:#666;font-weight:500">Valor justo</th></tr>'
                       + "".join(filas) + "</table>")
        bloques.append(f'<p style="font-size:13px;color:#555;margin:8px 0 0">En total {len(baratas)} de {len(acc)} acciones y ETFs están en zona de oportunidad.</p>')
        texto += [f"En total {len(baratas)} de {len(acc)} acciones y ETFs están en zona de oportunidad.", ""]

    if cri:
        nombres = ", ".join(e(a["tk"]) for a in cri_baja[:6])
        frase = f"{len(cri_baja)} de {len(cri)} en zona baja" + (f": {nombres}" if cri_baja else "")
        frase += f" y {len(cri_baja) - 6} más." if len(cri_baja) > 6 else "."
        bloques.append(h2("Cripto"))
        bloques.append(f'<p style="margin:0;font-size:14px">{frase}</p>')
        texto += ["CRIPTO", html.unescape(frase), ""]

    bloques.append(f'<p style="margin:28px 0 0"><a href="{sitio}" style="background:{VERDE};color:#fff;text-decoration:none;'
                   f'padding:12px 20px;border-radius:10px;font-weight:600;display:inline-block">Abrir el radar</a></p>')
    texto += [f"Abrir el radar: {sitio}", ""]

    pie = ("Guía orientativa con datos públicos, no es asesoramiento financiero: cada persona decide qué hacer con su dinero. "
           "Te llega porque te anotaste al resumen gratis en Valora.")
    cuerpo = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(asunto)}</title></head>
<body style="margin:0;background:#f4f5f4;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#222;line-height:1.45">
<div style="display:none;max-height:0;overflow:hidden">{e(asunto)}</div>
<table role="presentation" width="100%" style="background:#f4f5f4"><tr><td align="center" style="padding:16px 8px">
<table role="presentation" width="100%" style="max-width:600px;background:#fff;border-radius:14px"><tr><td style="padding:22px 20px">
<p style="margin:0 0 4px;font-weight:700;font-size:20px;color:{VERDE}">Valora</p>
<p style="margin:0 0 16px;color:#666;font-size:13px">Radar del {dia}</p>
{''.join(bloques)}
<p style="margin:30px 0 0;font-size:12px;color:#777">{pie}<br>
<a href="{{{{BAJA}}}}" style="color:#777">Darme de baja</a></p>
</td></tr></table></td></tr></table></body></html>"""
    texto += [pie, "Darme de baja: {{BAJA}}"]
    return asunto, cuerpo, "\n".join(texto)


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
               .replace('href="{{BAJA}}" style="color:#777">Darme de baja', f'href="{sitio}#premium" style="color:#777">Recibirlo gratis por email')
               .replace("Te llega porque te anotaste al resumen gratis en Valora.", "Así se ve el resumen diario por email."))
        WEB.parent.mkdir(parents=True, exist_ok=True)
        WEB.write_text(web, encoding="utf-8")
        print("Asunto:", asunto, "\n\n" + texto.replace("{{BAJA}}", sitio + "baja/?t=ejemplo"))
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
