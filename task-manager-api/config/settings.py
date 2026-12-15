"""Configuração da aplicação lida de variáveis de ambiente."""
import os
import secrets
from dataclasses import dataclass

DEFAULT_HOST = '127.0.0.1'
DEFAULT_PORT = 5000
DEFAULT_DATABASE_URL = 'sqlite:///tasks.db'


def _env_bool(name, default=False):
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _env_list(name, default):
    raw = os.environ.get(name, default)
    return tuple(item.strip() for item in raw.split(',') if item.strip())


@dataclass(frozen=True)
class Settings:
    debug: bool
    host: str
    port: int
    database_url: str
    secret_key: str
    secret_key_generated: bool
    admin_token: str | None
    cors_origins: tuple
    log_level: str

    @classmethod
    def from_env(cls):
        secret_key = os.environ.get('SECRET_KEY')
        return cls(
            debug=_env_bool('FLASK_DEBUG'),
            host=os.environ.get('APP_HOST', DEFAULT_HOST),
            port=int(os.environ.get('PORT', DEFAULT_PORT)),
            database_url=os.environ.get('DATABASE_URL', DEFAULT_DATABASE_URL),
            secret_key=secret_key or secrets.token_hex(32),
            secret_key_generated=not secret_key,
            admin_token=os.environ.get('ADMIN_TOKEN') or None,
            cors_origins=_env_list('CORS_ORIGINS', '*'),
            log_level=os.environ.get('LOG_LEVEL', 'INFO').upper(),
        )
