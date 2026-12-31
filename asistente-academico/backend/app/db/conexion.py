import sqlite3
from pathlib import Path

from app.core.config import ajustes

ESQUEMA = Path(__file__).with_name("esquema.sql")


def conectar() -> sqlite3.Connection:
    ajustes.carpeta_datos.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ajustes.carpeta_datos / "asistente.db", check_same_thread=False, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA secure_delete = ON")
    return con


def crear_tablas() -> None:
    con = conectar()
    con.executescript(ESQUEMA.read_text(encoding="utf-8"))
    con.close()


def obtener_db():
    con = conectar()
    try:
        with con:  # commit o rollback
            yield con
    finally:
        con.close()
