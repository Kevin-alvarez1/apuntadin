from pathlib import Path

from pypdf import PdfReader


class SinTexto(ValueError):
    """PDF cuyo contenido no se puede extraer (imágenes o escaneo)."""


def extraer(ruta: Path) -> str:
    if ruta.suffix == ".pdf":
        paginas = [p.extract_text() or "" for p in PdfReader(ruta).pages]
        texto = "\n".join(paginas)
        if len(texto.strip()) < 100 * len(paginas):  # casi solo pies de página
            raise SinTexto("El PDF casi no tiene texto extraíble")
    else:
        texto = ruta.read_text(encoding="utf-8", errors="replace")
    if not texto.strip():
        raise ValueError("No se encontró texto (¿es un PDF escaneado?)")
    return texto
