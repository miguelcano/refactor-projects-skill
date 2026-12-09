"""Persistência de produtos (queries parametrizadas)."""
from src.database import transaction

PRODUTO_COLUNAS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def produto_to_dict(row):
    return {coluna: row[coluna] for coluna in PRODUTO_COLUNAS}


class ProdutoModel:
    def __init__(self, get_db):
        self.get_db = get_db

    def listar(self):
        rows = self.get_db().execute("SELECT * FROM produtos").fetchall()
        return [produto_to_dict(row) for row in rows]

    def buscar_por_id(self, produto_id):
        row = self.get_db().execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        return produto_to_dict(row) if row else None

    def buscar(self, termo="", categoria=None, preco_min=None, preco_max=None):
        clausulas, params = ["1=1"], []
        if termo:
            clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            clausulas.append("categoria = ?")
            params.append(categoria)
        if preco_min is not None:
            clausulas.append("preco >= ?")
            params.append(preco_min)
        if preco_max is not None:
            clausulas.append("preco <= ?")
            params.append(preco_max)
        # Só fragmentos fixos são interpolados; os valores vão como parâmetros.
        rows = self.get_db().execute(
            "SELECT * FROM produtos WHERE " + " AND ".join(clausulas), params
        ).fetchall()
        return [produto_to_dict(row) for row in rows]

    def criar(self, nome, descricao, preco, estoque, categoria):
        db = self.get_db()
        with transaction(db):
            cursor = db.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                (nome, descricao, preco, estoque, categoria),
            )
        return cursor.lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        db = self.get_db()
        with transaction(db):
            db.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
                (nome, descricao, preco, estoque, categoria, produto_id),
            )

    def possui_itens_pedido(self, produto_id):
        row = self.get_db().execute(
            "SELECT 1 FROM itens_pedido WHERE produto_id = ? LIMIT 1", (produto_id,)
        ).fetchone()
        return row is not None

    def deletar(self, produto_id):
        db = self.get_db()
        with transaction(db):
            db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))

    def contar(self):
        return self.get_db().execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
