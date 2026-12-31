"""Llamada a Gemini con modelos de respaldo."""
import logging

from google import genai
from google.genai import errors, types

from app.core.config import ajustes

# modelo no disponible, cuota agotada o fallo temporal del servicio
REINTENTABLES = {404, 429, 500, 502, 503, 504}


def generar(prompt: str, *, cliente=None, **config) -> str:
    cliente = cliente or genai.Client(api_key=ajustes.gemini_api_key.get_secret_value())
    ultimo_error = None
    for modelo in ajustes.gemini_models:
        try:
            respuesta = cliente.models.generate_content(
                model=modelo,
                contents=prompt,
                config=types.GenerateContentConfig(store=False, **config),
            )
            if not respuesta.text:
                raise RuntimeError(f"{modelo} devolvió una respuesta vacía")
            return respuesta.text
        except errors.APIError as error:
            if error.code not in REINTENTABLES:
                raise  # p. ej. API key inválida: cambiar de modelo no ayuda
            logging.warning("%s falló (%s); probando el siguiente", modelo, error.code)
            ultimo_error = error
    if ultimo_error is None:
        raise RuntimeError("GEMINI_MODELS está vacío")
    raise ultimo_error
