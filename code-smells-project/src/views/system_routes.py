import logging
import sqlite3

from flask import Blueprint, jsonify

from src.controllers.health_controller import VERSAO_API

logger = logging.getLogger(__name__)

INDEX = {
    "mensagem": "Bem-vindo à API da Loja",
    "versao": VERSAO_API,
    "endpoints": {
        "produtos": "/produtos",
        "usuarios": "/usuarios",
        "pedidos": "/pedidos",
        "login": "/login",
        "relatorios": "/relatorios/vendas",
        "health": "/health",
    },
}


def create_system_routes(health_controller):
    bp = Blueprint("system", __name__)

    @bp.get("/")
    def index():
        return jsonify(INDEX)

    @bp.get("/health")
    def health_check():
        try:
            return jsonify(health_controller.status()), 200
        except sqlite3.Error:
            logger.exception("Health check falhou")
            return jsonify({"status": "erro", "detalhes": "Banco de dados indisponível"}), 500

    return bp
