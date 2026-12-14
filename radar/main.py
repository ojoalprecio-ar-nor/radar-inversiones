"""Radar de Inversiones: lee el mercado, evalúa cada activo, genera señales y avisa por Telegram.

Corre solo en GitHub Actions (ver .github/workflows/radar.yml). Para probarlo en tu PC:
    pip install -r requirements.txt
    python radar/main.py
"""
from __future__ import annotations

import html
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from analisis import control_calidad, evaluar  # noqa: E402
from portafolios import armar as armar_portafolios  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "docs" / "data.json"
FICHAS = RAIZ / "docs" / "fichas"
TZ_AR = timezone(timedelta(hours=-3))
CLASES = {"global": "Índices globales", "div": "Acciones de dividendos", "bonusd": "Bonos en dólares",
          "cer": "Bonos en pesos (CER)", "oro": "Oro", "btc": "Bitcoin", "liq": "Liquidez en dólares"}


def usd(v):
    return "US$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def cargar_json(p: Path, defecto):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return defecto


def telegram(texto: str):
    token, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("Telegram no configurado. Mensaje:\n" + texto)
        return
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          data={"chat_id": chat, "text": texto[:4000], "parse_mode": "HTML",
                                "disable_web_page_preview": "true"}, timeout=20)
        if not r.ok:
            print("Telegram respondió", r.status_code, r.text[:200])
    except Exception as e:  # noqa: BLE001
        print("No se pudo enviar a Telegram:", e)


def url_pagina():
    repo = os.getenv("GITHUB_REPOSITORY")
    if not repo or "/" not in repo:
        return None
    dueno, nombre = repo.split("/", 1)
    return f"https://{dueno.lower()}.github.io/{nombre}/"


def primer_dia_habil(hoy) -> bool:
    if hoy.weekday() >= 5:
        return False
    return hoy.day == 1 or (hoy.weekday() == 0 and hoy.day <= 3)


def valor_posicion(p: dict, activos: dict):
    if p.get("valor_usd") is not None:
        return float(p["valor_usd"])
    a = activos.get(str(p.get("tk", "")).upper())
    ratio = p.get("ratio") or (a or {}).get("ratio")
    if a and a.get("precio") and ratio and p.get("cant"):
        return float(p["cant"]) * a["precio"] / float(ratio)
    return None


def senales_cartera(cartera: dict, activos: dict, reglas: dict, hoy) -> list[dict]:
    out = []
    pos = cartera.get("pos") or []
    mix = cartera.get("mix") or {}
    vals, faltan = [], []
    for p in pos:
        v = valor_posicion(p, activos)
        if v is None:
            faltan.append(p.get("tk", "?"))
        else:
            vals.append((p, v))
    total = sum(v for _, v in vals)
    if total <= 0:
        return out
    por_clase = {}
    for p, v in vals:
        por_clase[p.get("clase", "otros")] = por_clase.get(p.get("clase", "otros"), 0) + v
    nota = f" (sin valuar: {', '.join(faltan)})" if faltan else ""

    if hoy.weekday() == 0:  # lunes: rebalanceo y concentración
        for k, objetivo in mix.items():
            peso = por_clase.get(k, 0) / total * 100
            if peso - objetivo > reglas["rebalanceo_puntos"]:
                out.append({"tipo": "rebalanceo", "tk": k,
                            "titulo": f"{CLASES.get(k, k)}: {peso:.0f} % (objetivo {objetivo} %)",
                            "detalle": "Se pasó del objetivo. Vendé una parte y pasala a lo que quedó atrás, o dejá de aportarle hasta que se equilibre." + nota})
        for p, v in vals:
            if p.get("clase") != "liq" and v / total * 100 > reglas["max_posicion"]:
                out.append({"tipo": "venta", "tk": p.get("tk"),
                            "titulo": f"{p.get('tk')} pesa {v / total * 100:.0f} % de tu cartera",
                            "detalle": f"Supera el máximo de {reglas['max_posicion']} % por posición. Considerá tomar una parte de ganancia."})

    if primer_dia_habil(hoy) and cartera.get("aporte"):
        aporte = float(cartera["aporte"])
        fin = total + aporte
        falta = {k: max(0.0, fin * o / 100 - por_clase.get(k, 0)) for k, o in mix.items()}
        suma = sum(falta.values()) or 1
        partes = [(k, aporte * f / suma) for k, f in falta.items() if aporte * f / suma >= 1]
        partes.sort(key=lambda x: -x[1])
        out.append({"tipo": "aporte", "tk": "",
                    "titulo": f"Aporte del mes: {usd(aporte)}",
                    "detalle": " · ".join(f"{CLASES.get(k, k)}: {usd(v)}" for k, v in partes)})
    return out


def nombre_cripto(a):
    return a["tk"] if a["nombre"].upper() == a["tk"] else f"{a['nombre']} ({a['tk']})"


def main():
    import proveedor

    cfg = cargar_json(RAIZ / "config.json", {})
    lic = proveedor.acciones_licenciadas(cfg)
    if lic:
        import fuente_licenciada as fl
        fl.configurar(cfg)
        print("Fuente de acciones: Twelve Data (licencia comercial)")
    else:
        from fuentes import aaa_fred, dolar_mep, leer_activo, mercados  # importa yfinance solo al correr
        print("Fuente de acciones: Yahoo Finance (solo uso personal)")
    reglas = cfg["reglas"]
    previo = cargar_json(DATA, {"activos": {}, "senales": []})
    prev_act = previo.get("activos", {})
    ahora = datetime.now(TZ_AR)
    hoy = ahora.date()
    if os.getenv("GITHUB_EVENT_NAME") == "schedule" and str(previo.get("actualizado", ""))[:10] == hoy.isoformat():
        print("Hoy ya se corrió el radar: esta corrida de respaldo no hace nada.")
        return

    if lic:
        # El bono AAA de Moody's tiene derechos de autor: se usa el bono del Tesoro a 10 años más una diferencia fija.
        aaa = fl.tasa_aaa(cfg)
        dif = str((cfg.get("fuente") or {}).get("diferencia_aaa", 0.8)).replace(".", ",")
        aaa_fuente = f"bono del Tesoro de EE.UU. a 10 años (FRED) + {dif} puntos"
        # El dólar MEP de DolarApi sale de otra web sin permiso para venderse: no se muestra el precio en pesos.
        mep = None
    else:
        aaa = aaa_fred()
        aaa_fuente = "FRED (Moody's AAA)"
        mep = dolar_mep() or previo.get("mep")
    if aaa is None:
        aaa, aaa_fuente = previo.get("aaa") or cfg["aaa_respaldo"], "valor de respaldo"

    activos, errores = {}, []
    for item in cfg["activos"]:
        tk = item["tk"].upper()
        viejo = prev_act.get(tk)
        if lic:
            if fl.es_merval(tk):
                # Las acciones en pesos (BYMA) necesitan un contrato aparte: con la fuente paga no se muestran.
                (FICHAS / f"{tk}.json").unlink(missing_ok=True)
                continue
            if viejo and viejo.get("fuente") != "twelvedata":
                viejo = None  # lo de Yahoo no se puede mostrar ni como dato viejo
        print("Leyendo", tk)
        try:
            a = fl.leer_activo(tk, aaa, cfg, hoy, viejo) if lic else leer_activo(tk, aaa, cfg, hoy)
            fc = a.pop("_ficha", None)
            if fc and a.get("serie"):  # la serie de precios va en la ficha: data.json queda liviano
                fc["serie"] = a.pop("serie")
            if fc:
                FICHAS.mkdir(parents=True, exist_ok=True)
                (FICHAS / f"{tk}.json").write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            problemas = control_calidad(a, viejo)
            if problemas:
                raise RuntimeError("; ".join(problemas))
            a["desactualizado"] = False
        except Exception as e:  # noqa: BLE001
            errores.append(f"{tk}: {e}")
            if not viejo:
                continue
            a = dict(viejo)
            a["desactualizado"] = True
        a["clase"] = item.get("clase")
        a["ratio"] = item.get("ratio")
        a["precio_cedear_usd"] = round(a["precio"] / a["ratio"], 4) if a.get("precio") and a.get("ratio") else None
        a["precio_cedear_ars"] = round(a["precio_cedear_usd"] * mep, 2) if a["precio_cedear_usd"] and mep else None
        activos[tk] = evaluar(a, reglas)

    # Criptomonedas: top por capitalización + las de config (por ejemplo, Nexo)
    from cripto import leer_criptos
    criptos, fng, err_c = leer_criptos(cfg)
    errores += err_c
    for tk, v in prev_act.items():
        if v.get("clase") == "cripto" and tk not in criptos and not criptos:
            criptos[tk] = dict(v, desactualizado=True)  # si falló todo, se muestra lo anterior
    for tk, a in criptos.items():
        if tk in activos:
            tk = tk + "-C"
            a["tk"] = tk
        activos[tk] = a

    # Señales del mercado: solo cambios de estado, para no repetir lo mismo todos los días.
    nuevas = []
    for tk, a in activos.items():
        if a.get("desactualizado"):
            continue
        antes = (prev_act.get(tk) or {}).get("estado")
        if a["estado"] == "barata" and antes != "barata":
            tope = a["valor_justo"] * (1 - reglas["margen_min"] / 100) if a.get("valor_justo") else (a.get("ma200") or a["precio"] * 1.02)
            tope = max(tope, a["precio"])
            ok = [c["t"] for c in a["checks"] if c["ok"]]
            nuevas.append({"tipo": "compra", "tk": tk, "titulo": f"{tk} entró en zona de oportunidad",
                           "detalle": ". ".join(ok) + ".",
                           "zona": f"Comprar de a poco hasta {usd(tope)} por acción (hoy {usd(a['precio'])})"})
        elif a["estado"] == "alerta" and antes != "alerta":
            nuevas.append({"tipo": "alerta", "tk": tk, "titulo": f"{tk}: posible recorte de dividendo",
                           "detalle": f"El último pago ({usd(a['ultimo_div']['monto'])}) es más bajo que los anteriores. Revisá si fue un recorte o un pago especial."})
        elif a.get("clase") == "cripto" and a["estado"] == "acumulacion" and antes != "acumulacion":
            ok = [c["t"] for c in a["checks"] if c["ok"]]
            nuevas.append({"tipo": "compra", "tk": tk, "titulo": f"{nombre_cripto(a)} en zona baja",
                           "detalle": ". ".join(ok) + ". Comprá de a poco, sin apalancamiento.",
                           "zona": f"Precio hoy {usd(a['precio'])}" + (f" · promedio 200 días {usd(a['ma200'])}" if a.get("ma200") else "")})
        elif a.get("clase") == "cripto" and a["estado"] == "euforia" and antes != "euforia":
            nuevas.append({"tipo": "venta", "tk": tk, "titulo": f"{nombre_cripto(a)} en zona de euforia",
                           "detalle": "Subió muy por encima de su promedio. Si se pasó de tu objetivo, tomá una parte de ganancia."})
        elif antes == "barata" and a["estado"] == "cara":
            nuevas.append({"tipo": "info", "tk": tk, "titulo": f"{tk} salió de zona de oportunidad",
                           "detalle": "Ya cotiza arriba de su valor justo."})

    cartera = {}
    if os.getenv("CARTERA_JSON"):
        try:
            cartera = json.loads(os.environ["CARTERA_JSON"])
        except json.JSONDecodeError as e:
            errores.append(f"CARTERA_JSON con formato inválido: {e}")
    privadas = senales_cartera(cartera, activos, reglas, hoy) if cartera else []

    fecha = hoy.isoformat()
    for s in nuevas:
        s["fecha"] = fecha
        s["id"] = f"{fecha}-{s['tk']}-{s['tipo']}"
    ids_previos = {s.get("id") for s in previo.get("senales", [])}
    publicas = [s for s in nuevas if s["id"] not in ids_previos]
    historial = (publicas + previo.get("senales", []))[:60]

    data = {
        "actualizado": ahora.isoformat(timespec="minutes"),
        "aaa": aaa, "aaa_fuente": aaa_fuente, "mep": mep,
        "reglas": reglas, "tasa": cfg["tasa_descuento"], "terminal": cfg["crecimiento_terminal"],
        "errores": errores,
        "activos": activos,
        "miedo_codicia": fng,
        "mercados": (fl.mercados() if lic else mercados()) or ([] if lic and not previo.get("fuentes", {}).get("acciones") == "twelvedata" else previo.get("mercados", [])),
        "fuentes": proveedor.fuentes(cfg),
        "portafolios": armar_portafolios(activos),
        "senales": historial,
    }
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Listo: {len(activos)} activos, {len(publicas)} señales nuevas, {len(errores)} errores")

    # Aviso por Telegram (tu cartera nunca se publica en la página: solo viaja en este mensaje).
    pagina = url_pagina()
    todas = publicas + privadas
    icono = {"compra": "🟢", "venta": "🔴", "rebalanceo": "🟡", "alerta": "⚠️", "aporte": "💵", "info": "ℹ️"}
    partes = []
    if todas:
        partes.append(f"<b>📡 Radar · {hoy.strftime('%d/%m')}</b>")
        for s in todas:
            linea = f"{icono.get(s['tipo'], '•')} <b>{html.escape(s['titulo'])}</b>\n{html.escape(s['detalle'])}"
            if s.get("zona"):
                linea += f"\n<i>{html.escape(s['zona'])}</i>"
            partes.append(linea)
    if hoy.weekday() == 0:
        baratas = sorted([a for a in activos.values() if a["estado"] == "barata"], key=lambda a: -(a.get("margen") or 0))
        resumen = "<b>Resumen semanal</b>\n"
        resumen += ("En zona de oportunidad: " + ", ".join(a["tk"] for a in baratas)) if baratas else "Nada en zona de oportunidad esta semana."
        acum = [a["tk"] for a in activos.values() if a.get("estado") == "acumulacion"]
        if acum:
            resumen += "\nCripto en acumulación: " + ", ".join(acum)
        if fng:
            resumen += f"\nMiedo y Codicia: {fng['valor']} ({fng['texto']})"
        partes.append(resumen)
    if len(errores) > len(cfg["activos"]) / 2:
        partes.append(f"⚠️ No se pudieron leer {len(errores)} activos. Se muestran los datos anteriores.")
    if partes:
        if pagina:
            partes.append(f'<a href="{pagina}">Abrir el radar</a>')
        partes.append("<i>Guía orientativa, no asesoramiento financiero.</i>")
        telegram("\n\n".join(partes))

    if len(errores) > len(cfg["activos"]) / 2:
        sys.exit(1)  # GitHub te avisa por mail cuando una corrida falla


if __name__ == "__main__":
    main()
