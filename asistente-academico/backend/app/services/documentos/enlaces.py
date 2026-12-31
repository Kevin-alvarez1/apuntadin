"""Descarga el audio de un video en línea (YouTube, Vimeo y otros sitios reconocidos)."""
import ipaddress
import socket
import uuid
from urllib.parse import urlsplit

from app.core.config import ajustes

LIMITE_BYTES = 2 * 1024**3


def validar_url(url: str) -> None:
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.hostname:
        raise ValueError("El enlace debe empezar con http:// o https://")
    try:
        direcciones = socket.getaddrinfo(partes.hostname, None)
    except OSError:
        raise ValueError("No se pudo encontrar ese sitio")
    if not all(ipaddress.ip_address(d[4][0]).is_global for d in direcciones):
        raise ValueError("No se permiten direcciones de tu red local")


def descargar(url: str) -> str:
    """Devuelve la ruta del audio descargado, relativa a la carpeta de datos."""
    from yt_dlp import YoutubeDL

    validar_url(url)
    carpeta = ajustes.carpeta_datos / "importados"
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = uuid.uuid4().hex
    opciones = {
        "format": "bestaudio/best",
        "outtmpl": str(carpeta / f"{nombre}.%(ext)s"),
        "noplaylist": True,
        "max_filesize": LIMITE_BYTES,
        # solo sitios reconocidos: nunca descargar de una URL cualquiera
        "allowed_extractors": ["default", "-generic"],
        "socket_timeout": 30,
    }
    with YoutubeDL(opciones) as ydl:
        ydl.download([url])
    archivos = [a for a in carpeta.glob(f"{nombre}.*") if a.suffix != ".part"]
    if not archivos:
        raise ValueError("No se pudo descargar el video (¿supera los 2 GB?)")
    return f"importados/{archivos[0].name}"