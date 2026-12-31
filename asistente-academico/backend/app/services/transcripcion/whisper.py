"""Transcripción local. El modelo se carga por trabajo y se libera al terminar."""
import gc
import logging
from pathlib import Path

from app.core.config import ajustes


def _transcribir(ruta: Path, dispositivo: str, tipo: str) -> str:
    from faster_whisper import WhisperModel  # import diferido: es pesado

    modelo = WhisperModel(ajustes.whisper_model, device=dispositivo, compute_type=tipo)
    try:
        segmentos, _ = modelo.transcribe(str(ruta), vad_filter=True)
        return "\n".join(f"[{int(s.start) // 60:02d}:{int(s.start) % 60:02d}] {s.text.strip()}" for s in segmentos)
    finally:
        del modelo
        gc.collect()


def transcribir(ruta: Path) -> str:
    import ctranslate2

    texto = None
    if ctranslate2.get_cuda_device_count() > 0:
        try:
            texto = _transcribir(ruta, "cuda", "int8_float16")
        except (RuntimeError, ValueError):
            logging.exception("Falló la GPU; se usará la CPU")
    if texto is None:
        texto = _transcribir(ruta, "cpu", "int8")
    if not texto:
        raise ValueError("No se detectó voz en el archivo")
    return texto
