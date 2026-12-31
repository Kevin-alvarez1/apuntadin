import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.db.conexion import obtener_db

router = APIRouter(prefix="/api/materias", tags=["materias"])


class MateriaNueva(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str = Field(min_length=1, max_length=80)


class ClaseNueva(BaseModel):
    titulo: str = Field(default="", max_length=120)


@router.get("")
def listar(db: sqlite3.Connection = Depends(obtener_db)):
    return [dict(f) for f in db.execute("SELECT * FROM materia ORDER BY nombre")]


@router.post("", status_code=201)
def crear(datos: MateriaNueva, db: sqlite3.Connection = Depends(obtener_db)):
    try:
        cur = db.execute("INSERT INTO materia (nombre) VALUES (?)", (datos.nombre,))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Esa materia ya existe")
    db.commit()
    return {"id": cur.lastrowid, "nombre": datos.nombre}


def _exigir_materia(db, materia_id: int) -> None:
    if not db.execute("SELECT 1 FROM materia WHERE id = ?", (materia_id,)).fetchone():
        raise HTTPException(404, "Materia no encontrada")


@router.get("/{materia_id}/clases")
def listar_clases(materia_id: int, db: sqlite3.Connection = Depends(obtener_db)):
    _exigir_materia(db, materia_id)
    filas = db.execute("SELECT * FROM clase WHERE materia_id = ? ORDER BY numero", (materia_id,))
    return [dict(f) for f in filas]


@router.post("/{materia_id}/clases", status_code=201)
def crear_clase(materia_id: int, datos: ClaseNueva, db: sqlite3.Connection = Depends(obtener_db)):
    _exigir_materia(db, materia_id)
    cur = db.execute(
        "INSERT INTO clase (materia_id, numero, titulo) "
        "SELECT ?, COALESCE(MAX(numero), 0) + 1, ? FROM clase WHERE materia_id = ?",
        (materia_id, datos.titulo, materia_id),
    )
    db.commit()
    return dict(db.execute("SELECT * FROM clase WHERE id = ?", (cur.lastrowid,)).fetchone())
