from flask import Blueprint, jsonify

from src.middlewares.auth import require_admin_token


def create_relatorio_routes(controller):
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    @require_admin_token
    def relatorio_vendas():
        return jsonify({"dados": controller.vendas(), "sucesso": True}), 200

    return bp
