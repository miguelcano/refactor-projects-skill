"""Casos de uso de pedidos."""
from src.validators import validar_pedido, validar_status


class PedidoController:
    def __init__(self, pedido_model, notifier):
        self.pedidos = pedido_model
        self.notifier = notifier

    def criar(self, dados):
        usuario_id, itens = validar_pedido(dados)
        resultado = self.pedidos.criar(usuario_id, itens)
        self.notifier.pedido_criado(resultado["pedido_id"], usuario_id)
        return resultado

    def listar_todos(self):
        return self.pedidos.listar()

    def listar_do_usuario(self, usuario_id):
        return self.pedidos.listar(usuario_id)

    def atualizar_status(self, pedido_id, dados):
        novo_status = validar_status(dados)
        self.pedidos.atualizar_status(pedido_id, novo_status)
        self.notifier.status_alterado(pedido_id, novo_status)
