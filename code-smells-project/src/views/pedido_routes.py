from flask import Blueprint, jsonify, request

from src.middlewares.auth import require_admin_token


def create_pedido_routes(controller):
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    def criar_pedido():
        resultado = controller.criar(request.get_json(silent=True))
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201

    @bp.get("/pedidos")
    @require_admin_token
    def listar_todos_pedidos():
        return jsonify({"dados": controller.listar_todos(), "sucesso": True}), 200

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    @require_admin_token
    def listar_pedidos_usuario(usuario_id):
        return jsonify({"dados": controller.listar_do_usuario(usuario_id), "sucesso": True}), 200

    @bp.put("/pedidos/<int:pedido_id>/status")
    @require_admin_token
    def atualizar_status_pedido(pedido_id):
        controller.atualizar_status(pedido_id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

    return bp
