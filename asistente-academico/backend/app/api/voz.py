import hashlib
import json
import sqlite3
import threading
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.core.config import ajustes
from app.db.conexion import obtener_db
from app.services.tts.voz import redactar, sintetizar

router = APIRouter(prefix="/api/clases", tags=["voz"])
Idioma = Literal["es", "en"]
candado = threading.Lock()  # una sola síntesis a la vez


def _base(clase_id: int, idioma: str):
    return ajustes.carpeta_datos / "tts" / f"clase{clase_id}_{idioma}"


@router.post("/{clase_id}/voz")
def preparar(clase_id: int, idioma: Idioma = "es", db: sqlite3.Connection = Depends(obtener_db)):
    apunte = db.execute("SELECT markdown FROM apunte WHERE clase_id = ?", (clase_id,)).fetchone()
    if not apunte:
        raise HTTPException(404, "Esta clase aún no tiene apuntes")
    version = hashlib.sha256(apunte["markdown"].encode()).hexdigest()[:12]
    mp3, datos = _base(clase_id, idioma).with_suffix(".mp3"), _base(clase_id, idioma).with_suffix(".json")
    with candado:
        guardado = json.loads(datos.read_text("utf-8")) if datos.exists() and mp3.exists() else {}
        if guardado.get("version") != version:  # nuevo o los apuntes cambiaron
            try:
                audio, frases = sintetizar(redactar(apunte["markdown"], idioma), idioma)
            except Exception as error:
                raise HTTPException(502, str(error)[:200])
            mp3.parent.mkdir(parents=True, exist_ok=True)
            mp3.write_bytes(audio)
            guardado = {"version": version, "frases": frases}
            datos.write_text(json.dumps(guardado, ensure_ascii=False), "utf-8")
    return {"frases": guardado["frases"], "audio": f"/api/clases/{clase_id}/voz.mp3?idioma={idioma}&v={version}"}


@router.get("/{clase_id}/voz.mp3")
def audio(clase_id: int, idioma: Idioma = "es"):
    ruta = _base(clase_id, idioma).with_suffix(".mp3")
    if not ruta.exists():
        raise HTTPException(404, "Aún no se ha generado")
    return FileResponse(ruta, media_type="audio/mpeg")