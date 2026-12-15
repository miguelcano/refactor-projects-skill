"""Operações administrativas (rotas protegidas pelo guard de token)."""
import logging
import sqlite3

from src.errors import AppError, ValidationError

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, admin_model):
        self.admin = admin_model

    def resetar_banco(self):
        self.admin.resetar()
        logger.warning("Banco de dados resetado via /admin/reset-db")

    def executar_query(self, dados):
        sql = dados.get("sql", "") if isinstance(dados, dict) else ""
        if not isinstance(sql, str) or not sql.strip():
            raise ValidationError("Query não informada")
        if not sql.strip().upper().startswith("SELECT"):
            raise ValidationError("Apenas consultas SELECT são permitidas")
        try:
            return self.admin.consultar_somente_leitura(sql)
        except sqlite3.Error:
            logger.exception("Falha ao executar query administrativa")
            raise AppError("Erro ao executar a query", status_code=500)
