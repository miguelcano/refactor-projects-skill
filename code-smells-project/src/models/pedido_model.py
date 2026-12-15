"""Acesso a dados de pedidos: criação transacional e listagem sem N+1."""
from src.errors import ValidationError

PEDIDOS_COM_ITENS_SQL = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    {where}
    ORDER BY p.id, i.id
"""
PRODUTO_DESCONHECIDO = "Desconhecido"


class PedidoModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def criar(self, usuario_id, itens):
        """Grava pedido, itens e baixa de estoque numa única transação (rollback em qualquer erro)."""
        db = self._get_db()
        with db:
            ids = sorted({item["produto_id"] for item in itens})
            placeholders = ", ".join("?" for _ in ids)
            produtos = {
                row["id"]: row
                for row in db.execute(
                    f"SELECT id, nome, preco, estoque FROM produtos WHERE id IN ({placeholders})", ids
                )
            }
            total = 0
            for item in itens:
                produto = produtos.get(item["produto_id"])
                if produto is None:
                    raise ValidationError("Produto " + str(item["produto_id"]) + " não encontrado", with_sucesso=True)
                if produto["estoque"] < item["quantidade"]:
                    raise ValidationError("Estoque insuficiente para " + produto["nome"], with_sucesso=True)
                total = total + (produto["preco"] * item["quantidade"])

            pedido_id = db.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)", (usuario_id, total)
            ).lastrowid
            for item in itens:
                produto = produtos[item["produto_id"]]
                db.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], produto["preco"]),
                )
                # baixa condicional: impede estoque negativo sob concorrência
                baixa = db.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                    (item["quantidade"], item["produto_id"], item["quantidade"]),
                )
                if baixa.rowcount == 0:
                    raise ValidationError("Estoque insuficiente para " + produto["nome"], with_sucesso=True)
        return {"pedido_id": pedido_id, "total": total}

    def listar(self, usuario_id=None):
        if usuario_id is None:
            rows = self._get_db().execute(PEDIDOS_COM_ITENS_SQL.format(where="")).fetchall()
        else:
            rows = self._get_db().execute(
                PEDIDOS_COM_ITENS_SQL.format(where="WHERE p.usuario_id = ?"), (usuario_id,)
            ).fetchall()
        pedidos = {}
        for row in rows:
            pedido = pedidos.setdefault(row["id"], {
                "id": row["id"],
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            })
            if row["item_id"] is not None:
                pedido["itens"].append({
                    "produto_id": row["produto_id"],
                    "produto_nome": row["produto_nome"] or PRODUTO_DESCONHECIDO,
                    "quantidade": row["quantidade"],
                    "preco_unitario": row["preco_unitario"],
                })
        return list(pedidos.values())

    def atualizar_status(self, pedido_id, novo_status):
        db = self._get_db()
        with db:
            db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))

    def resumo_vendas(self):
        row = self._get_db().execute(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COUNT(CASE WHEN status = 'pendente' THEN 1 END) AS pendentes,
                   COUNT(CASE WHEN status = 'aprovado' THEN 1 END) AS aprovados,
                   COUNT(CASE WHEN status = 'cancelado' THEN 1 END) AS cancelados
            FROM pedidos
            """
        ).fetchone()
        return dict(row)
