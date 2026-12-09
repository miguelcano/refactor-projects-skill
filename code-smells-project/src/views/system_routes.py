import logging
import sqlite3

from flask import Blueprint, jsonify

logger = logging.getLogger(__name__)


def create_system_routes(health_controller, api_version):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": api_version,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    @bp.get("/health")
    def health_check():
        try:
            return jsonify(health_controller.status()), 200
        except sqlite3.Error:
            # O health check mantém seu formato próprio de erro.
            logger.exception("Health check falhou")
            return jsonify({"status": "erro", "detalhes": "Banco de dados indisponível"}), 500

    return bp
