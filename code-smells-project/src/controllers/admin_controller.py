import logging

from src.errors import ValidationError

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, admin_model):
        self.admin = admin_model

    def resetar_banco(self):
        self.admin.resetar()
        logger.warning("Banco de dados resetado via /admin/reset-db")

    def consultar(self, dados):
        sql = (dados or {}).get("sql", "") if isinstance(dados, dict) else ""
        if not sql or not isinstance(sql, str):
            raise ValidationError("Query não informada")
        if not sql.strip().upper().startswith("SELECT"):
            raise ValidationError("Apenas consultas SELECT são permitidas")
        return self.admin.consultar_somente_leitura(sql)
