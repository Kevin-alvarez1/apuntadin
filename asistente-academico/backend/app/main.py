from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

ORIGENES = {"http://localhost:5173", "http://127.0.0.1:5173"}

app = FastAPI(title="Asistente Académico", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def validar_origen(request: Request, call_next):
    origen = request.headers.get("origin")
    if origen and origen not in ORIGENES:
        return JSONResponse({"detail": "Origen no permitido"}, status_code=403)
    return await call_next(request)


@app.get("/api/salud")
def salud():
    return {"estado": "ok"}
