"""Cada materia tiene un color propio, sin repetir."""
import colorsys
import sqlite3


def en_uso(con: sqlite3.Connection, color: str, salvo: int | None = None) -> bool:
    return con.execute("SELECT 1 FROM materia WHERE lower(color) = lower(?) AND id IS NOT ?",
                       (color, salvo)).fetchone() is not None


def color_libre(con: sqlite3.Connection) -> str:
    paso = 0
    while True:  # saltos del ángulo áureo: tonos bien separados
        r, g, b = colorsys.hsv_to_rgb((0.04 + paso * 0.618) % 1, 0.65, 0.8)
        color = f"#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}"
        if not en_uso(con, color):
            return color
        paso += 1