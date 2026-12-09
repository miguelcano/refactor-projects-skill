class HealthController:
    def __init__(self, produto_model, usuario_model, pedido_model, settings):
        self.produtos = produto_model
        self.usuarios = usuario_model
        self.pedidos = pedido_model
        self.settings = settings

    def status(self):
        # Não expõe configuração sensível (secret_key, debug, db_path).
        return {
            "status": "ok",
            "database": "connected",
            "counts": {
                "produtos": self.produtos.contar(),
                "usuarios": self.usuarios.contar(),
                "pedidos": self.pedidos.contar(),
            },
            "versao": self.settings.API_VERSION,
            "ambiente": self.settings.APP_ENV,
        }
