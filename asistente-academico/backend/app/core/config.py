from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parents[3]


class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")

    gemini_api_key: SecretStr = SecretStr("")
    # En orden de preferencia: si uno falla, se prueba el siguiente
    gemini_models: list[str] = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite"]
    whisper_model: str = "large-v3-turbo"
    trabajador: bool = True
    carpeta_datos: Path = RAIZ / "data"
    tts_voz_es: str = "es_MX-claude-high"
    tts_voz_en: str = "en_US-lessac-medium"
    carpeta_modelos: Path = RAIZ / "modelos"

ajustes = Ajustes()
