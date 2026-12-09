"""Notificações de pedidos. Implementação padrão: registra no log (troque por e-mail/SMS reais)."""
import logging


class NotificationService:
    def __init__(self, logger=None):
        self.logger = logger or logging.getLogger("notificacoes")

    def pedido_criado(self, pedido_id, usuario_id):
        self.logger.info("EMAIL: Pedido %s criado para usuario %s", pedido_id, usuario_id)
        self.logger.info("SMS: Seu pedido foi recebido!")
        self.logger.info("PUSH: Novo pedido recebido pelo sistema")

    def status_alterado(self, pedido_id, status):
        if status == "aprovado":
            self.logger.info("Pedido %s foi aprovado! Preparar envio.", pedido_id)
        elif status == "cancelado":
            self.logger.info("Pedido %s cancelado. Devolver estoque.", pedido_id)
