"""Entry point: `python app.py` (configuração via variáveis de ambiente; ver .env.example)."""
import logging

from src.app import configure_logging, create_app
from src.config import load_settings

settings = load_settings()
configure_logging(settings.DEBUG)
app = create_app(settings)

if __name__ == "__main__":
    logging.getLogger(__name__).info("Servidor iniciado em http://%s:%s", settings.APP_HOST, settings.PORT)
    app.run(host=settings.APP_HOST, port=settings.PORT, debug=settings.DEBUG)
