import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.db.conexion import obtener_db

router = APIRouter(prefix="/api/tareas", tags=["tareas"])


class DesdeNota(BaseModel):
    nota_id: int


@router.get("")
def listar(db: sqlite3.Connection = Depends(obtener_db)):
    return [dict(f) for f in db.execute("SELECT * FROM tarea ORDER BY id")]


@router.post("", status_code=201)
def crear_desde_nota(datos: DesdeNota, db: sqlite3.Connection = Depends(obtener_db)):
    nota = db.execute("SELECT n.texto, c.materia_id FROM nota n JOIN clase c ON c.id = n.clase_id "
                      "WHERE n.id = ?", (datos.nota_id,)).fetchone()
    if not nota:
        raise HTTPException(404, "Nota no encontrada")
    if db.execute("SELECT 1 FROM tarea WHERE nota_id = ?", (datos.nota_id,)).fetchone():
        raise HTTPException(409, "Esa nota ya es una tarea")
    cur = db.execute("INSERT INTO tarea (materia_id, titulo, nota_id) VALUES (?, ?, ?)",
                     (nota["materia_id"], nota["texto"], datos.nota_id))
    db.commit()
    return {"id": cur.lastrowid}