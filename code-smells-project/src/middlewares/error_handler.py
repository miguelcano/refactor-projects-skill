"""Tratamento de erros centralizado: mesmo formato JSON que a API já usava."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.errors import AppError

logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INTERNO = "Erro interno do servidor"


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        corpo = {"erro": err.message}
        if err.include_sucesso:
            corpo["sucesso"] = False
        return jsonify(corpo), err.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):
            return err  # 404/405 de rota inexistente seguem o comportamento padrão do Flask
        logger.exception("Erro não tratado")
        return jsonify({"erro": MENSAGEM_ERRO_INTERNO}), 500
