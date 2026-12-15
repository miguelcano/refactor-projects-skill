"""Acesso a dados de produtos (queries parametrizadas)."""

PRODUTO_COLUNAS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


class ProdutoModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self):
        rows = self._get_db().execute(f"SELECT {PRODUTO_COLUNAS} FROM produtos").fetchall()
        return [dict(row) for row in rows]

    def buscar_por_id(self, produto_id):
        row = self._get_db().execute(
            f"SELECT {PRODUTO_COLUNAS} FROM produtos WHERE id = ?", (produto_id,)
        ).fetchone()
        return dict(row) if row else None

    def buscar(self, termo="", categoria=None, preco_min=None, preco_max=None):
        clauses, params = ["1=1"], []
        if termo:
            clauses.append("(nome LIKE ? OR descricao LIKE ?)")
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            clauses.append("categoria = ?")
            params.append(categoria)
        if preco_min is not None:
            clauses.append("preco >= ?")
            params.append(preco_min)
        if preco_max is not None:
            clauses.append("preco <= ?")
            params.append(preco_max)
        # apenas fragmentos fixos são interpolados; valores vão como parâmetros
        sql = f"SELECT {PRODUTO_COLUNAS} FROM produtos WHERE {' AND '.join(clauses)}"
        return [dict(row) for row in self._get_db().execute(sql, params).fetchall()]

    def criar(self, nome, descricao, preco, estoque, categoria):
        db = self._get_db()
        with db:
            cursor = db.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                (nome, descricao, preco, estoque, categoria),
            )
        return cursor.lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        db = self._get_db()
        with db:
            db.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
                (nome, descricao, preco, estoque, categoria, produto_id),
            )

    def deletar(self, produto_id):
        db = self._get_db()
        with db:
            db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
