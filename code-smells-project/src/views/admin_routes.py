from flask import Blueprint, jsonify, request

from src.middlewares.auth import require_admin_token


def create_admin_routes(controller):
    bp = Blueprint("admin", __name__)

    @bp.post("/admin/reset-db")
    @require_admin_token
    def reset_database():
        controller.resetar_banco()
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    @bp.post("/admin/query")
    @require_admin_token
    def executar_query():
        dados = controller.executar_query(request.get_json(silent=True))
        return jsonify({"dados": dados, "sucesso": True}), 200

    return bp
