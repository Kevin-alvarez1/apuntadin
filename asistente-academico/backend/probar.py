"""Prueba rápida: importa a la materia «Prueba» y muestra los apuntes.

    python probar.py                                    la grabación más reciente
    python probar.py data/audio_temp/20261230-223325    una carpeta o archivo del proyecto
"""
import sys
import tempfile
import time
from pathlib import Path

import httpx

from app.core.config import ajustes


def buscar(texto: str | None) -> Path:
    """Convierte una ruta relativa (con / o \\) en el archivo a importar."""
    ruta = Path((texto or "audio_temp").replace("\\", "/"))
    if not ruta.is_absolute():
        partes = ruta.parts[1:] if ruta.parts[:1] == ("data",) else ruta.parts
        ruta = ajustes.carpeta_datos.joinpath(*partes)
    if ruta.is_file():
        return ruta
    audios = sorted(ruta.rglob("*.mp3"), key=lambda a: (a.stat().st_mtime, a.name))
    if not audios:
        sys.exit(f"No hay ningún audio en {ruta}")
    if texto is None:
        ruta = audios[-1].parent
    partes_audio = sorted(ruta.glob("*.mp3"))
    if len(partes_audio) <= 1:
        return partes_audio[0] if partes_audio else audios[-1]
    unido = Path(tempfile.gettempdir()) / f"{ruta.name}.mp3"  # bloques antiguos de 1 minuto
    unido.write_bytes(b"".join(a.read_bytes() for a in partes_audio))
    return unido


api = httpx.Client(base_url="http://127.0.0.1:8000/api", timeout=600)
api.post("/materias", json={"nombre": "Prueba"})
materia = next(m for m in api.get("/materias").json() if m["nombre"] == "Prueba")
clase = api.post(f"/materias/{materia['id']}/clases", json={}).json()
origen = sys.argv[1] if len(sys.argv) > 1 else None
if origen and origen.startswith(("http://", "https://")):
    print("Procesando enlace", flush=True)
    r = api.post(f"/clases/{clase['id']}/enlace", json={"url": origen})
else:
    ruta = buscar(origen)
    print("Procesando", ruta.name, flush=True)
    with ruta.open("rb") as f:
        r = api.post(f"/clases/{clase['id']}/importar", files={"archivo": (ruta.name, f)})
    r.raise_for_status()
while True:
    t = api.get(f"/trabajos/{r.json()['trabajo_id']}").json()
    if t["estado"] in ("listo", "error"):
        break
    time.sleep(2)
if t["estado"] == "error":  
    sys.exit("Error: " + t["error"])
a = api.get(f"/clases/{clase['id']}/apuntes").json()
print(a["markdown"], *a["mapas"], *(f"Nota: {n['texto']}" for n in a["notas"]), sep="\n\n")