# Asistente Académico

Requisitos: Python 3.11 o superior y Node.js 22.12 o superior.

## Preparar
1. Copia `.env.example` a `.env` y pon tu API key (en Linux: `chmod 600 .env`).
2. `python -m venv .venv` y actívalo (`source .venv/bin/activate`; en Windows `.venv\Scripts\activate`).
3. `pip install -r backend/requirements.txt`
4. `cd frontend && npm install`

## Ejecutar (dos terminales, desde la raíz)
- `uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000`
- `cd frontend && npm run dev` y abre http://127.0.0.1:5173
