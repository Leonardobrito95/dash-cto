"""
Settings
========
Única fonte de verdade para configuração da aplicação.
Usa pydantic-settings para carregar do arquivo .env ou variáveis de ambiente.
Todas as variáveis DEVEM ser definidas no .env (sem defaults com segredos).
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import List
import os


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── MongoDB ────────────────────────────────────────────────────────────────
    mongo_uri: str
    db_name: str = "suite"

    # ── OPA Suite API ──────────────────────────────────────────────────────────
    opa_token: str
    opa_base_url: str = "https://sua-instancia.opasuite.com.br/api/v1"
    opa_limit: int = 500

    # ── CORS ───────────────────────────────────────────────────────────────────
    # No .env use formato JSON array: ["http://a","http://b"]
    allowed_origins: List[str] = ["http://localhost:8005"]

    # ── Business Logic ─────────────────────────────────────────────────────────
    batch_size: int = 2000
    max_results: int = 50000
    cache_ttl: int = 300  # segundos

    @field_validator("opa_base_url", mode="before")
    @classmethod
    def strip_trailing_slash(cls, v: str) -> str:
        return v.rstrip("/")


# Instância singleton — importar de qualquer módulo:
#   from app.settings import settings
settings = Settings()
