"""Procesa los trabajos pendientes, de uno en uno."""
import json
import logging
import sqlite3
import time

from app.core.config import ajustes
from app.services.documentos.texto import SinTexto, extraer
from app.services.ia.apuntes import generar_apuntes, leer_pdf
from app.services.transcripcion.whisper import transcribir
from app.services.documentos.enlaces import descargar
from app.services.ia.youtube import es_youtube, transcribir_youtube

MULTIMEDIA = {"audio", "video"}


def _estado(con, trabajo, estado: str, clase: str, error: str | None = None) -> None:
    con.execute("UPDATE trabajo SET estado = ?, error = ? WHERE id = ?", (estado, error, trabajo["id"]))
    con.execute("UPDATE clase SET estado = ? WHERE id = ?", (clase, trabajo["clase_id"]))
    con.commit()


def _procesar(con: sqlite3.Connection, trabajo) -> None:
    clase_id = trabajo["clase_id"]
    filas = con.execute("SELECT * FROM material WHERE clase_id = ? ORDER BY id", (clase_id,))
    materiales = [dict(f) for f in filas]
    partes = []
    anterior = con.execute("SELECT markdown FROM apunte WHERE clase_id = ?", (clase_id,)).fetchone()
    if anterior:  # el audio previo puede estar ya borrado: no perder lo que aportó
        partes.append("APUNTES ANTERIORES (consérvalos e intégralos):\n" + anterior["markdown"])

    for m in materiales:
        if m["tipo"] == "enlace" and not m["texto"]:
            # en adelante es un video importado: mismas reglas de borrado
            if es_youtube(m["ruta"]):
                _estado(con, trabajo, "en_proceso", "transcribiendo")
                m["texto"], m["ruta"] = transcribir_youtube(m["ruta"]), None
            else:
                _estado(con, trabajo, "en_proceso", "descargando")
                m["ruta"] = descargar(m["ruta"])
            m["tipo"] = "video"
            con.execute("UPDATE material SET tipo = 'video', ruta = ?, texto = ? WHERE id = ?",
                        (m["ruta"], m["texto"], m["id"]))
            con.commit()
        texto = m["texto"]
        if not texto and m["ruta"]:
            ruta = ajustes.carpeta_datos / m["ruta"]
            if m["tipo"] in MULTIMEDIA:
                _estado(con, trabajo, "en_proceso", "transcribiendo")
                texto = transcribir(ruta)
            else:
                try:
                    texto = extraer(ruta)
                except SinTexto:
                    texto = leer_pdf(ruta)
            con.execute("UPDATE material SET texto = ? WHERE id = ?", (texto, m["id"]))
            con.commit()  # si Gemini falla, no se transcribe de nuevo
        if texto:
            partes.append(texto)

    _estado(con, trabajo, "en_proceso", "generando")
    r = generar_apuntes("\n\n---\n\n".join(partes))

    with con:  # todo o nada
        con.execute("DELETE FROM apunte WHERE clase_id = ?", (clase_id,))
        con.execute("INSERT INTO apunte (clase_id, markdown, mapas) VALUES (?, ?, ?)",
                    (clase_id, r.apuntes_markdown, json.dumps(r.mapas, ensure_ascii=False)))
        con.execute("DELETE FROM nota WHERE clase_id = ? AND id NOT IN "
                    "(SELECT nota_id FROM tarea WHERE nota_id IS NOT NULL)", (clase_id,))
        con.executemany("INSERT INTO nota (clase_id, texto, minuto) VALUES (?, ?, ?)",
                        [(clase_id, n.texto, n.minuto) for n in r.notas])
        con.execute("UPDATE clase SET titulo = CASE WHEN titulo = '' THEN ? ELSE titulo END, "
                    "generado_en = ? WHERE id = ?", (r.titulo, int(time.time()), clase_id))
    _estado(con, trabajo, "listo", "lista")

    for m in materiales:  # de los documentos basta el texto extraído
        if m["tipo"] not in MULTIMEDIA and m["ruta"]:
            (ajustes.carpeta_datos / m["ruta"]).unlink(missing_ok=True)
            con.execute("UPDATE material SET ruta = NULL WHERE id = ?", (m["id"],))
    con.commit()


def procesar_siguiente(con: sqlite3.Connection) -> bool:
    trabajo = con.execute("SELECT * FROM trabajo WHERE estado = 'en_cola' ORDER BY id LIMIT 1").fetchone()
    if not trabajo:
        return False
    try:
        _procesar(con, trabajo)
    except Exception as error:
        logging.exception("Falló el trabajo %s", trabajo["id"])
        con.rollback()
        _estado(con, trabajo, "error", "error", str(error)[:300])
    return True
