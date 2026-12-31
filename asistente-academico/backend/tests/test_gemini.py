from types import SimpleNamespace

import pytest
from google.genai import errors

from app.core.config import ajustes
from app.services.ia.gemini import generar


def cliente_falso(fallos):
    usados = []

    def generate_content(model, contents, config):
        usados.append(model)
        if model in fallos:
            raise errors.APIError(fallos[model], {"error": {"message": "x"}})
        return SimpleNamespace(text="ok")

    return SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)), usados


def test_pasa_al_siguiente_modelo():
    primero, segundo = ajustes.gemini_models[:2]
    cliente, usados = cliente_falso({primero: 429})
    assert generar("hola", cliente=cliente) == "ok"
    assert usados == [primero, segundo]


def test_clave_invalida_no_reintenta():
    cliente, usados = cliente_falso({ajustes.gemini_models[0]: 401})
    with pytest.raises(errors.APIError):
        generar("hola", cliente=cliente)
    assert len(usados) == 1
