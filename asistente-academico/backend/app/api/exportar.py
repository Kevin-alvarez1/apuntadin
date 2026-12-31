import logging
import subprocess
import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api", tags=["exportar"])


class DocumentoPDF(BaseModel):
    html: str = Field(min_length=1, max_length=8_000_000)


@router.post("/exportar/pdf")
def exportar_pdf(documento: DocumentoPDF) -> Response:
    try:
        with tempfile.TemporaryDirectory(prefix="apuntadin-pdf-") as temporal:
            entrada = Path(temporal) / "apuntes.html"
            salida = Path(temporal) / "apuntes.pdf"
            perfil = Path(temporal) / "perfil"
            entrada.write_text(documento.html, encoding="utf-8")
            subprocess.run(
                [
                    "chromium",
                    "--headless",
                    "--no-sandbox",
                    "--disable-gpu",
                    "--disable-dev-shm-usage",
                    "--disable-background-networking",
                    "--disable-javascript",
                    "--disable-crash-reporter",
                    "--disable-breakpad",
                    "--no-zygote",
                    "--single-process",
                    "--no-pdf-header-footer",
                    f"--user-data-dir={perfil}",
                    f"--print-to-pdf={salida}",
                    entrada.as_uri(),
                ],
                check=True,
                timeout=60,
                capture_output=True,
            )
            pdf = salida.read_bytes()
    except (OSError, subprocess.SubprocessError) as error:
        logging.exception("No se pudo generar el PDF")
        raise HTTPException(503, "No se pudo generar el PDF") from error

    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="apuntes.pdf"'},
    )