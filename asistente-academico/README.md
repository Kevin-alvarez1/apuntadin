# Asistente Académico

## Con Docker (recomendado)
Necesitas Docker con Compose (en Windows, Docker Desktop con WSL2).

1. Copia `.env.example` a `.env` y pon tu API key.
2. `docker compose up --build` y abre http://127.0.0.1:5173

Con GPU NVIDIA: `docker compose -f compose.yaml -f compose.gpu.yaml up --build`
(en Linux hace falta además NVIDIA Container Toolkit).

En Linux, si tu usuario no tiene UID 1000 (`id -u`), da permiso de escritura a `data/`.

## Pruebas
`pip install -r backend/requirements-dev.txt` y luego, dentro de `backend/`, `python -m pytest`.
