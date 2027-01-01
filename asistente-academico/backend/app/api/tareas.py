import sqlite3
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.db.conexion import obtener_db

router = APIRouter(prefix="/api/tareas", tags=["tareas"])
Columna = Literal["por_hacer", "en_proceso", "revision", "hecho"]


class Nueva(BaseModel):
    """Con nota_id se crea desde una nota; si no, a mano."""
    model_config = ConfigDict(str_strip_whitespace=True)
    nota_id: int | None = None
    materia_id: int | None = None
    titulo: str = Field(default="", max_length=300)
    fecha_limite: date | None = None
    importancia: int = Field(default=5, ge=1, le=10)


class Cambios(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    materia_id: int | None = None
    titulo: str | None = Field(default=None, min_length=1, max_length=300)
    fecha_limite: date | None = None
    importancia: int | None = Field(default=None, ge=1, le=10)
    columna: Columna | None = None


def _exigir_materia(db, materia_id) -> None:
    if not db.execute("SELECT 1 FROM materia WHERE id = ?", (materia_id,)).fetchone():
        raise HTTPException(404, "Materia no encontrada")


@router.get("")
def listar(db: sqlite3.Connection = Depends(obtener_db)):
    return [dict(f) for f in db.execute(
        "SELECT t.*, m.nombre AS materia, m.color FROM tarea t LEFT JOIN materia m ON m.id = t.materia_id "
        "ORDER BY t.importancia DESC, t.fecha_limite IS NULL, t.fecha_limite, t.id")]


@router.post("", status_code=201)
def crear(datos: Nueva, db: sqlite3.Connection = Depends(obtener_db)):
    materia_id, titulo = datos.materia_id, datos.titulo
    if datos.nota_id is not None:
        nota = db.execute("SELECT n.texto, c.materia_id FROM nota n JOIN clase c ON c.id = n.clase_id "
                          "WHERE n.id = ?", (datos.nota_id,)).fetchone()
        if not nota:
            raise HTTPException(404, "Nota no encontrada")
        if db.execute("SELECT 1 FROM tarea WHERE nota_id = ?", (datos.nota_id,)).fetchone():
            raise HTTPException(409, "Esa nota ya es una tarea")
        materia_id, titulo = nota["materia_id"], nota["texto"]
    else:
        if not titulo:
            raise HTTPException(422, "Escribe un título")
        _exigir_materia(db, materia_id)
    fecha = datos.fecha_limite.isoformat() if datos.fecha_limite else None
    cur = db.execute("INSERT INTO tarea (materia_id, titulo, fecha_limite, importancia, nota_id) VALUES (?, ?, ?, ?, ?)",
                     (materia_id, titulo, fecha, datos.importancia, datos.nota_id))
    db.commit()
    return {"id": cur.lastrowid}


@router.patch("/{tarea_id}")
def cambiar(tarea_id: int, datos: Cambios, db: sqlite3.Connection = Depends(obtener_db)):
    # solo los campos enviados; las claves salen del modelo, no del usuario
    cambios = datos.model_dump(exclude_unset=True, mode="json")
    if any(v is None for k, v in cambios.items() if k != "fecha_limite") or not cambios:
        raise HTTPException(422, "Cambios no válidos")
    if "materia_id" in cambios:
        _exigir_materia(db, cambios["materia_id"])
    campos = ", ".join(f"{k} = ?" for k in cambios)
    cur = db.execute(f"UPDATE tarea SET {campos} WHERE id = ?", (*cambios.values(), tarea_id))
    if not cur.rowcount:
        raise HTTPException(404, "Tarea no encontrada")
    db.commit()
    return {"id": tarea_id}


@router.delete("/{tarea_id}")
def borrar(tarea_id: int, db: sqlite3.Connection = Depends(obtener_db)):
    if not db.execute("DELETE FROM tarea WHERE id = ?", (tarea_id,)).rowcount:
        raise HTTPException(404, "Tarea no encontrada")
    db.commit()
    return {"borrada": tarea_id}