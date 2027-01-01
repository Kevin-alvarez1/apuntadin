import json
import sqlite3
import uuid
from pathlib import Path
from app.workers.limpieza import borrar_archivo
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel, Field
from app.workers.limpieza import borrar_archivo, registrar_grabacion
from app.core.config import ajustes
from app.db.conexion import obtener_db
from app.services.documentos.enlaces import validar_url

router = APIRouter(prefix="/api", tags=["clases"])

TIPOS = {".pdf": "documento", ".txt": "documento", ".md": "documento",
         ".mp3": "audio", ".wav": "audio", ".m4a": "audio", ".ogg": "audio",
         ".mp4": "video", ".mkv": "video", ".webm": "video"}
LIMITE_BYTES = 2 * 1024**3


@router.post("/clases/{clase_id}/importar", status_code=202)
def importar(clase_id: int, archivo: UploadFile, db: sqlite3.Connection = Depends(obtener_db)):
    clase = db.execute("SELECT materia_id FROM clase WHERE id = ?", (clase_id,)).fetchone()
    if not clase:
        raise HTTPException(404, "Clase no encontrada")
    if db.execute("SELECT 1 FROM trabajo WHERE clase_id = ? AND estado IN ('en_cola','en_proceso')",
                  (clase_id,)).fetchone():
        raise HTTPException(409, "Esta clase ya se está procesando")
    extension = Path(archivo.filename or "").suffix.lower()
    if extension not in TIPOS:
        raise HTTPException(415, "Tipo de archivo no admitido")

    relativa = f"importados/{uuid.uuid4().hex}{extension}"  # nunca el nombre del usuario
    destino = ajustes.carpeta_datos / relativa
    destino.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with destino.open("wb") as salida:
        while bloque := archivo.file.read(1024 * 1024):
            total += len(bloque)
            if total > LIMITE_BYTES:
                break
            salida.write(bloque)
    if total > LIMITE_BYTES:
        destino.unlink()
        raise HTTPException(413, "El archivo supera los 2 GB")

    # un enlace que nunca se pudo descargar no debe bloquear los siguientes envíos
    db.execute("DELETE FROM material WHERE clase_id = ? AND tipo = 'enlace' AND texto IS NULL", (clase_id,))
    material = db.execute("INSERT INTO material (materia_id, clase_id, tipo, ruta) VALUES (?, ?, ?, ?)",
                          (clase["materia_id"], clase_id, TIPOS[extension], relativa)).lastrowid
    registrar_grabacion(db, clase_id, destino)
    trabajo = db.execute("INSERT INTO trabajo (tipo, clase_id, material_id) VALUES ('procesar', ?, ?)",
                         (clase_id, material)).lastrowid
    # sin generado_en el borrado programado no toca el audio nuevo
    db.execute("UPDATE clase SET estado = 'en_cola', generado_en = NULL WHERE id = ?", (clase_id,))
    db.commit()
    return {"trabajo_id": trabajo}


@router.get("/trabajos/{trabajo_id}")
def ver_trabajo(trabajo_id: int, db: sqlite3.Connection = Depends(obtener_db)):
    fila = db.execute("SELECT id, estado, error, clase_id FROM trabajo WHERE id = ?", (trabajo_id,)).fetchone()
    if not fila:
        raise HTTPException(404, "Trabajo no encontrado")
    return dict(fila)


@router.post("/trabajos/{trabajo_id}/reintentar", status_code=202)
def reintentar(trabajo_id: int, db: sqlite3.Connection = Depends(obtener_db)):
    cur = db.execute("UPDATE trabajo SET estado = 'en_cola', error = NULL WHERE id = ? AND estado = 'error'",
                     (trabajo_id,))
    if not cur.rowcount:
        raise HTTPException(409, "Solo se reintentan trabajos con error")
    db.commit()
    return {"trabajo_id": trabajo_id}


@router.get("/clases/{clase_id}/apuntes")
def ver_apuntes(clase_id: int, db: sqlite3.Connection = Depends(obtener_db)):
    apunte = db.execute("SELECT markdown, mapas FROM apunte WHERE clase_id = ?", (clase_id,)).fetchone()
    if not apunte:
        raise HTTPException(404, "Esta clase aún no tiene apuntes")
    notas = db.execute("SELECT id, texto, minuto FROM nota WHERE clase_id = ?", (clase_id,))
    return {"markdown": apunte["markdown"], "mapas": json.loads(apunte["mapas"]), "notas": [dict(n) for n in notas]}


class Enlace(BaseModel):
    url: str = Field(max_length=2000)


@router.post("/clases/{clase_id}/enlace", status_code=202)
def importar_enlace(clase_id: int, datos: Enlace, db: sqlite3.Connection = Depends(obtener_db)):
    clase = db.execute("SELECT materia_id FROM clase WHERE id = ?", (clase_id,)).fetchone()
    if not clase:
        raise HTTPException(404, "Clase no encontrada")
    if db.execute("SELECT 1 FROM trabajo WHERE clase_id = ? AND estado IN ('en_cola','en_proceso')",
                  (clase_id,)).fetchone():
        raise HTTPException(409, "Esta clase ya se está procesando")
    try:
        validar_url(datos.url)
    except ValueError as error:
        raise HTTPException(422, str(error))
    # un enlace que nunca se pudo descargar no debe bloquear los siguientes envíos
    db.execute("DELETE FROM material WHERE clase_id = ? AND tipo = 'enlace' AND texto IS NULL", (clase_id,))
    material = db.execute("INSERT INTO material (materia_id, clase_id, tipo, ruta) VALUES (?, ?, 'enlace', ?)",
                          (clase["materia_id"], clase_id, datos.url)).lastrowid
    trabajo = db.execute("INSERT INTO trabajo (tipo, clase_id, material_id) VALUES ('procesar', ?, ?)",
                         (clase_id, material)).lastrowid
    db.execute("UPDATE clase SET estado = 'en_cola', generado_en = NULL WHERE id = ?", (clase_id,))
    db.commit()
    return {"trabajo_id": trabajo}

class Confirmacion(BaseModel):
    confirmacion: str


@router.delete("/clases/{clase_id}")
def borrar_clase(clase_id: int, datos: Confirmacion, db: sqlite3.Connection = Depends(obtener_db)):
    clase = db.execute("SELECT c.numero, m.nombre FROM clase c JOIN materia m ON m.id = c.materia_id "
                       "WHERE c.id = ?", (clase_id,)).fetchone()
    if not clase:
        raise HTTPException(404, "Clase no encontrada")
    validas = {f"{clase['nombre']} - {palabra} {clase['numero']}".casefold() for palabra in ("clase", "class")}
    if datos.confirmacion.strip().casefold() not in validas:
        raise HTTPException(422, "El texto no coincide")
    if db.execute("SELECT 1 FROM trabajo WHERE clase_id = ? AND estado IN ('en_cola','en_proceso')",
                  (clase_id,)).fetchone():
        raise HTTPException(409, "Esta clase se está procesando")

    rutas = [f["ruta"] for f in db.execute(
        "SELECT ruta FROM material WHERE clase_id = ? AND ruta IS NOT NULL AND tipo != 'enlace' "
        "UNION SELECT ruta FROM grabacion WHERE clase_id = ?", (clase_id, clase_id))]
    # las tareas solo se desvinculan al borrar la nota, así que van primero
    db.execute("DELETE FROM tarea WHERE nota_id IN (SELECT id FROM nota WHERE clase_id = ?)", (clase_id,))
    db.execute("DELETE FROM clase WHERE id = ?", (clase_id,))  # arrastra apuntes, notas y material
    db.commit()

    for ruta in rutas:
        borrar_archivo(ruta)
    for audio in (ajustes.carpeta_datos / "tts").glob(f"clase{clase_id}_*"):
        audio.unlink(missing_ok=True)
    return {"borrada": clase_id}