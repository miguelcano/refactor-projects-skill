"""Configuração lida de variáveis de ambiente, com defaults seguros para desenvolvimento."""
import logging
import os
import secrets

logger = logging.getLogger(__name__)

TRUE_VALUES = ("1", "true", "yes", "on")


class Settings:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.DEBUG = env.get("FLASK_DEBUG", "false").strip().lower() in TRUE_VALUES
        self.APP_HOST = env.get("APP_HOST", "127.0.0.1")
        self.PORT = int(env.get("PORT", "5000"))
        self.DATABASE_PATH = env.get("DATABASE_PATH", "loja.db")
        self.CORS_ORIGINS = [o.strip() for o in env.get("CORS_ORIGINS", "*").split(",") if o.strip()]
        self.ADMIN_TOKEN = env.get("ADMIN_TOKEN", "")
        self.SECRET_KEY = env.get("SECRET_KEY") or secrets.token_hex(32)
        if not env.get("SECRET_KEY"):
            logger.warning("SECRET_KEY não definida; usando chave efêmera de desenvolvimento")
        if not self.ADMIN_TOKEN:
            logger.warning("ADMIN_TOKEN não definido; rotas protegidas responderão 403")


def load_settings(env=None):
    return Settings(env)
