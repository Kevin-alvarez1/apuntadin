import sqlite3
from pathlib import Path

from app.core.config import ajustes
from app.db.colores import color_libre

ESQUEMA = Path(__file__).with_name("esquema.sql")


def conectar() -> sqlite3.Connection:
    ajustes.carpeta_datos.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ajustes.carpeta_datos / "asistente.db", check_same_thread=False, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA secure_delete = ON")
    return con

def _migrar(con: sqlite3.Connection) -> None:
    """Añade columnas nuevas sin perder los datos que ya existen."""
    for tabla, columna, tipo in (("materia", "color", "TEXT"), ("tarea", "importancia", "INTEGER NOT NULL DEFAULT 5")):
        if columna not in [f["name"] for f in con.execute(f"PRAGMA table_info({tabla})")]:
            con.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {tipo}")
    for f in con.execute("SELECT id FROM materia WHERE color IS NULL").fetchall():
        con.execute("UPDATE materia SET color = ? WHERE id = ?", (color_libre(con), f["id"]))
    con.commit()

def crear_tablas() -> None:
    con = conectar()
    con.executescript(ESQUEMA.read_text(encoding="utf-8"))
    _migrar(con)
    con.close()


def obtener_db():
    con = conectar()
    try:
        with con:  # commit o rollback
            yield con
    finally:
        con.close()
