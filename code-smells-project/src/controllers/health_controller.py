"""Health check sem exposição de configuração."""

VERSAO_API = "1.0.0"


class HealthController:
    def __init__(self, admin_model):
        self.admin = admin_model

    def status(self):
        return {
            "status": "ok",
            "database": "connected",
            "counts": self.admin.contagens(),
            "versao": VERSAO_API,
            "ambiente": "producao",
        }
