import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from app.api import clases, exportar, materias, tareas, voz, grabacion
from app.core.config import ajustes
from app.db.conexion import conectar, crear_tablas
from app.workers.cola import procesar_siguiente
from app.workers.limpieza import borrar_vencidos

ORIGENES = {"http://localhost:5173", "http://127.0.0.1:5173"}

def _limpiar() -> None:
    con = conectar()
    try:
        borrar_vencidos(con)
    finally:
        con.close()


async def _limpiar_cada_minuto() -> None:
    while True:  # la primera pasada recoge lo vencido con la app cerrada
        try:
            await asyncio.to_thread(_limpiar)
        except Exception:
            logging.exception("Falló el borrado programado")
        await asyncio.sleep(60)


def _procesar() -> bool:
    con = conectar()
    try:
        return procesar_siguiente(con)
    finally:
        con.close()


async def _atender_cola() -> None:
    con = conectar()
    with con:  # lo que quedó a medias al cerrar vuelve a la cola
        con.execute("UPDATE trabajo SET estado = 'en_cola' WHERE estado = 'en_proceso'")
    con.close()
    while True:
        try:
            if await asyncio.to_thread(_procesar):
                continue
        except Exception:
            logging.exception("Falló la cola de trabajos")
        await asyncio.sleep(2)


@asynccontextmanager
async def ciclo(app: FastAPI):
    crear_tablas()
    tarea = asyncio.create_task(_limpiar_cada_minuto())
    cola = asyncio.create_task(_atender_cola()) if ajustes.trabajador else None
    yield
    tarea.cancel()
    if cola:
        cola.cancel()


app = FastAPI(title="Asistente Académico", lifespan=ciclo, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(grabacion.router)
app.include_router(materias.router)
app.include_router(clases.router)
app.include_router(tareas.router)
app.include_router(exportar.router)
app.include_router(voz.router)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "backend"])


@app.middleware("http")
async def validar_origen(request: Request, call_next):
    origen = request.headers.get("origin")
    if origen and origen not in ORIGENES:
        return JSONResponse({"detail": "Origen no permitido"}, status_code=403)
    return await call_next(request)


@app.get("/api/salud")
def salud():
    return {"estado": "ok"}
