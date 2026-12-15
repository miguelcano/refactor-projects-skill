"""Error handler central: erros de domínio no formato {"erro": ...}; detalhes internos só no log."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.errors import AppError

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        body = {"erro": err.message}
        if err.with_sucesso:
            body["sucesso"] = False
        return jsonify(body), err.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):
            return err
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
