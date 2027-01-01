"""Borrado programado. Las rutas en la base son relativas a la carpeta de datos."""
import sqlite3
import time
import filecmp
from pathlib import Path
from app.core.config import ajustes

PLAZO_AUDIO_S = 29 * 60  # se revisa cada minuto: nunca pasa de 30
PLAZO_CUESTIONARIO_S = 3 * 24 * 3600


def borrar_archivo(ruta: str) -> None:
    base = ajustes.carpeta_datos.resolve()
    destino = (base / ruta).resolve()
    if destino.is_relative_to(base):  # nunca borrar fuera de data/
        destino.unlink(missing_ok=True)
        carpeta = destino.parent  # la carpeta de una grabación no debe quedar vacía
        if carpeta.parent == base / "audio_temp" and carpeta.is_dir() and not any(carpeta.iterdir()):
            carpeta.rmdir()

def registrar_grabacion(con: sqlite3.Connection, clase_id: int, copia: Path) -> None:
    """Si lo subido salió del grabador, anota el original para borrarlo junto con la copia."""
    for original in (ajustes.carpeta_datos / "audio_temp").rglob("*.mp3"):
        if filecmp.cmp(original, copia, shallow=False):
            con.execute("INSERT INTO grabacion (clase_id, ruta) VALUES (?, ?)",
                        (clase_id, original.relative_to(ajustes.carpeta_datos).as_posix()))

def borrar_vencidos(con: sqlite3.Connection, ahora: float | None = None) -> None:
    ahora = ahora or time.time()
    limite = ahora - PLAZO_AUDIO_S
    # generado_en solo se llena cuando apuntes, mapas y notas quedaron guardados
    for g in con.execute(
        "SELECT g.id, g.ruta FROM grabacion g JOIN clase c ON c.id = g.clase_id WHERE c.generado_en <= ?",
        (limite,),
    ).fetchall():
        borrar_archivo(g["ruta"])
        con.execute("DELETE FROM grabacion WHERE id = ?", (g["id"],))  # arrastra la transcripción
    for m in con.execute(
        "SELECT m.id, m.ruta FROM material m JOIN clase c ON c.id = m.clase_id "
        "WHERE c.generado_en <= ? AND m.tipo IN ('audio','video') AND (m.ruta IS NOT NULL OR m.texto IS NOT NULL)",
        (limite,),
    ).fetchall():
        if m["ruta"]:
            borrar_archivo(m["ruta"])
        con.execute("UPDATE material SET ruta = NULL, texto = NULL WHERE id = ?", (m["id"],))
    con.execute("DELETE FROM cuestionario WHERE creado_en <= ?", (ahora - PLAZO_CUESTIONARIO_S,))
    con.commit()
