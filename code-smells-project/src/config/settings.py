"""Configuração da aplicação lida de variáveis de ambiente (com defaults seguros)."""
import logging
import os
import secrets
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

API_VERSION = "1.0.0"


def _bool(name, default="false"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def _list(name, default):
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    SECRET_KEY: str
    DEBUG: bool = False
    HOST: str = "127.0.0.1"
    PORT: int = 5000
    DATABASE_PATH: str = "loja.db"
    CORS_ORIGINS: list = field(default_factory=lambda: ["*"])
    ADMIN_TOKEN: str = ""
    APP_ENV: str = "producao"
    SEED_ADMIN_PASSWORD: str = ""
    API_VERSION: str = API_VERSION


def load_settings():
    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        logger.warning("SECRET_KEY não definida; usando chave efêmera de desenvolvimento")
        secret_key = secrets.token_hex(32)
    return Settings(
        SECRET_KEY=secret_key,
        DEBUG=_bool("FLASK_DEBUG"),
        HOST=os.environ.get("APP_HOST", "127.0.0.1"),
        PORT=int(os.environ.get("PORT", "5000")),
        DATABASE_PATH=os.environ.get("DATABASE_PATH", "loja.db"),
        CORS_ORIGINS=_list("CORS_ORIGINS", "*"),
        ADMIN_TOKEN=os.environ.get("ADMIN_TOKEN", ""),
        APP_ENV=os.environ.get("APP_ENV", "producao"),
        SEED_ADMIN_PASSWORD=os.environ.get("SEED_ADMIN_PASSWORD", ""),
    )
