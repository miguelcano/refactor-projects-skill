"""Operações administrativas e de diagnóstico sobre o banco."""
from src.database import connect_read_only

TABELAS_RESET = ("itens_pedido", "pedidos", "produtos", "usuarios")


class AdminModel:
    def __init__(self, get_db, database_path):
        self._get_db = get_db
        self._database_path = database_path

    def contagens(self):
        db = self._get_db()
        db.execute("SELECT 1")
        row = db.execute(
            """
            SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
                   (SELECT COUNT(*) FROM usuarios) AS usuarios,
                   (SELECT COUNT(*) FROM pedidos) AS pedidos
            """
        ).fetchone()
        return dict(row)

    def resetar(self):
        db = self._get_db()
        with db:
            for tabela in TABELAS_RESET:  # nomes fixos, não vêm do cliente
                db.execute(f"DELETE FROM {tabela}")

    def consultar_somente_leitura(self, sql):
        """Executa uma única instrução numa conexão aberta em modo somente leitura."""
        connection = connect_read_only(self._database_path)
        try:
            return [dict(row) for row in connection.execute(sql).fetchall()]
        finally:
            connection.close()
