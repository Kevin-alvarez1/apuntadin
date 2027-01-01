"""Órdenes para el grabador, que corre en Windows y pregunta cada segundo qué hacer."""
import sqlite3
import time

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.config import ajustes
from app.db.conexion import obtener_db

router = APIRouter(prefix="/api", tags=["grabacion"])
ACTIVOS = ("pedida", "grabando", "deteniendo")
estado = {"visto": 0.0, "sesion": None}


class Inicio(BaseModel):
    microfono: bool = False


class Latido(BaseModel):
    estado: str  # libre, grabando, terminado o error
    clase_id: int | None = None
    segundos: int = 0
    nivel: float = 0
    archivo: str | None = None
    error: str | None = None


def _conectado() -> bool:
    return time.time() - estado["visto"] < 5


@router.get("/grabacion")
def ver():
    return {"conectado": _conectado(), "sesion": estado["sesion"]}


@router.post("/clases/{clase_id}/grabacion", status_code=202)
def iniciar(clase_id: int, datos: Inicio, db: sqlite3.Connection = Depends(obtener_db)):
    if not db.execute("SELECT 1 FROM clase WHERE id = ?", (clase_id,)).fetchone():
        raise HTTPException(404, "Clase no encontrada")
    if not _conectado():
        raise HTTPException(503, "El grabador no está abierto")
    if estado["sesion"] and estado["sesion"]["estado"] in ACTIVOS:
        raise HTTPException(409, "Ya hay una grabación en curso")
    estado["sesion"] = {"clase_id": clase_id, "estado": "pedida", "microfono": datos.microfono}
    return estado["sesion"]


@router.delete("/grabacion")
def detener():
    sesion = estado["sesion"]
    if sesion and sesion["estado"] == "pedida":
        estado["sesion"] = None
    elif sesion and sesion["estado"] == "grabando":
        sesion["estado"] = "deteniendo"
    return ver()


def _importar(db: sqlite3.Connection, clase_id: int, archivo: str) -> int:
    base = (ajustes.carpeta_datos / "audio_temp").resolve()
    ruta = (ajustes.carpeta_datos / archivo).resolve()
    if not (ruta.is_relative_to(base) and ruta.suffix == ".mp3" and ruta.is_file()):
        raise ValueError("No se encontró la grabación")
    clase = db.execute("SELECT materia_id FROM clase WHERE id = ?", (clase_id,)).fetchone()
    if not clase:
        raise ValueError("La clase ya no existe; el audio quedó en data/audio_temp")
    # se usa el mismo archivo, sin copia: el borrado programado lo elimina
    material = db.execute("INSERT INTO material (materia_id, clase_id, tipo, ruta) VALUES (?, ?, 'audio', ?)",
                          (clase["materia_id"], clase_id, archivo)).lastrowid
    trabajo = db.execute("INSERT INTO trabajo (tipo, clase_id, material_id) VALUES ('procesar', ?, ?)",
                         (clase_id, material)).lastrowid
    db.execute("UPDATE clase SET estado = 'en_cola', generado_en = NULL WHERE id = ?", (clase_id,))
    db.commit()
    return trabajo


@router.post("/grabador/latido")
def latido(datos: Latido, db: sqlite3.Connection = Depends(obtener_db)):
    estado["visto"] = time.time()
    sesion = estado["sesion"]
    if datos.estado == "grabando":
        if not sesion or sesion["estado"] not in ACTIVOS:  # la API se reinició a media grabación
            sesion = estado["sesion"] = {"clase_id": datos.clase_id, "estado": "grabando"}
        if sesion["estado"] == "pedida":
            sesion["estado"] = "grabando"
        sesion.update(segundos=datos.segundos, nivel=datos.nivel)
    elif datos.estado == "terminado":
        try:
            trabajo = _importar(db, datos.clase_id, datos.archivo)
            estado["sesion"] = {"clase_id": datos.clase_id, "estado": "enviada", "trabajo_id": trabajo}
        except ValueError as error:
            estado["sesion"] = {"clase_id": datos.clase_id, "estado": "error", "error": str(error)}
        return {"orden": "nada"}
    elif datos.estado == "error":
        estado["sesion"] = {"clase_id": datos.clase_id, "estado": "error", "error": datos.error}
        return {"orden": "nada"}
    elif sesion and sesion["estado"] == "pedida":
        return {"orden": "grabar", "clase_id": sesion["clase_id"], "microfono": sesion["microfono"]}
    elif sesion and sesion["estado"] in ACTIVOS:
        sesion.update(estado="error", error="El grabador se reinició durante la grabación")
    return {"orden": "parar" if sesion and sesion["estado"] == "deteniendo" else "nada"}