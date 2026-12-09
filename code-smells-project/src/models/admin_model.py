"""Operações administrativas sobre o banco (usadas apenas atrás do guard de admin)."""
from src.database import transaction

RESET_STATEMENTS = (
    "DELETE FROM itens_pedido",
    "DELETE FROM pedidos",
    "DELETE FROM produtos",
    "DELETE FROM usuarios",
)


class AdminModel:
    def __init__(self, get_db):
        self.get_db = get_db

    def resetar(self):
        db = self.get_db()
        with transaction(db):
            for statement in RESET_STATEMENTS:
                db.execute(statement)

    def consultar_somente_leitura(self, sql):
        """Executa uma única consulta com a conexão em modo query_only (nenhuma escrita possível)."""
        db = self.get_db()
        db.execute("PRAGMA query_only = ON")
        try:
            rows = db.execute(sql).fetchall()
        finally:
            db.execute("PRAGMA query_only = OFF")
        return [dict(row) for row in rows]
