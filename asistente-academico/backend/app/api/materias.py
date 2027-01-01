import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from app.core.config import ajustes
from app.workers.limpieza import borrar_archivo

from app.db.colores import color_libre, en_uso
from app.db.conexion import obtener_db

router = APIRouter(prefix="/api/materias", tags=["materias"])


class MateriaNueva(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str = Field(min_length=1, max_length=80)
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")


class Color(BaseModel):
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class ClaseNueva(BaseModel):
    titulo: str = Field(default="", max_length=120)


@router.get("")
def listar(db: sqlite3.Connection = Depends(obtener_db)):
    return [dict(f) for f in db.execute("SELECT * FROM materia ORDER BY nombre")]


@router.post("", status_code=201)
def crear(datos: MateriaNueva, db: sqlite3.Connection = Depends(obtener_db)):
    color = (datos.color or color_libre(db)).lower()
    if en_uso(db, color):
        raise HTTPException(409, "Ese color ya lo usa otra materia")
    try:
        cur = db.execute("INSERT INTO materia (nombre, color) VALUES (?, ?)", (datos.nombre, color))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Esa materia ya existe")
    db.commit()
    return {"id": cur.lastrowid, "nombre": datos.nombre, "color": color}


@router.patch("/{materia_id}")
def cambiar_color(materia_id: int, datos: Color, db: sqlite3.Connection = Depends(obtener_db)):
    if en_uso(db, datos.color, salvo=materia_id):
        raise HTTPException(409, "Ese color ya lo usa otra materia")
    if not db.execute("UPDATE materia SET color = ? WHERE id = ?", (datos.color.lower(), materia_id)).rowcount:
        raise HTTPException(404, "Materia no encontrada")
    db.commit()
    return {"id": materia_id}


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

class Confirmacion(BaseModel):
    confirmacion: str


@router.delete("/{materia_id}")
def borrar(materia_id: int, datos: Confirmacion, db: sqlite3.Connection = Depends(obtener_db)):
    materia = db.execute("SELECT nombre FROM materia WHERE id = ?", (materia_id,)).fetchone()
    if not materia:
        raise HTTPException(404, "Materia no encontrada")
    if datos.confirmacion != materia["nombre"]:
        raise HTTPException(422, "El nombre no coincide")
    if db.execute("SELECT 1 FROM trabajo t JOIN clase c ON c.id = t.clase_id "
                  "WHERE c.materia_id = ? AND t.estado IN ('en_cola','en_proceso')", (materia_id,)).fetchone():
        raise HTTPException(409, "Hay una clase de esta materia procesándose")

    rutas = [f["ruta"] for f in db.execute(
        "SELECT ruta FROM material WHERE materia_id = ? AND ruta IS NOT NULL AND tipo != 'enlace' "
        "UNION SELECT g.ruta FROM grabacion g JOIN clase c ON c.id = g.clase_id WHERE c.materia_id = ?",
        (materia_id, materia_id))]
    clases = [f["id"] for f in db.execute("SELECT id FROM clase WHERE materia_id = ?", (materia_id,))]
    db.execute("DELETE FROM materia WHERE id = ?", (materia_id,))  # arrastra clases, apuntes, notas y tareas
    db.commit()

    for ruta in rutas:
        borrar_archivo(ruta)
    for clase_id in clases:  # resúmenes de voz
        for audio in (ajustes.carpeta_datos / "tts").glob(f"clase{clase_id}_*"):
            audio.unlink(missing_ok=True)
    return {"borrada": materia_id}