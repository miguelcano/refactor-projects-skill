"""Persistência de pedidos e itens: transações atômicas e leitura sem N+1."""
from src.database import transaction
from src.errors import AppError

PRODUTO_DESCONHECIDO = "Desconhecido"

_SELECT_PEDIDOS_COM_ITENS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


class PedidoModel:
    def __init__(self, get_db):
        self.get_db = get_db

    def criar(self, usuario_id, itens):
        """Cria pedido + itens + baixa de estoque numa única transação (tudo ou nada)."""
        db = self.get_db()
        with transaction(db, immediate=True):
            ids = sorted({item["produto_id"] for item in itens})
            marcadores = ",".join("?" * len(ids))
            produtos = {
                row["id"]: row
                for row in db.execute(
                    f"SELECT id, nome, preco, estoque FROM produtos WHERE id IN ({marcadores})", ids
                ).fetchall()
            }

            total = 0
            for item in itens:
                produto = produtos.get(item["produto_id"])
                if produto is None:
                    raise AppError("Produto " + str(item["produto_id"]) + " não encontrado", include_sucesso=True)
                if produto["estoque"] < item["quantidade"]:
                    raise AppError("Estoque insuficiente para " + produto["nome"], include_sucesso=True)
                total = total + (produto["preco"] * item["quantidade"])

            cursor = db.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)", (usuario_id, total)
            )
            pedido_id = cursor.lastrowid

            for item in itens:
                produto = produtos[item["produto_id"]]
                db.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], produto["preco"]),
                )
                baixa = db.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                    (item["quantidade"], item["produto_id"], item["quantidade"]),
                )
                if baixa.rowcount != 1:
                    # Mesmo produto repetido no pedido ou estoque consumido: desfaz tudo.
                    raise AppError("Estoque insuficiente para " + produto["nome"], include_sucesso=True)

        return {"pedido_id": pedido_id, "total": total}

    def listar(self, usuario_id=None):
        sql = _SELECT_PEDIDOS_COM_ITENS
        params = ()
        if usuario_id is not None:
            sql += " WHERE p.usuario_id = ?"
            params = (usuario_id,)
        sql += " ORDER BY p.id, i.id"

        pedidos = {}
        for row in self.get_db().execute(sql, params).fetchall():
            pedido = pedidos.get(row["id"])
            if pedido is None:
                pedido = pedidos[row["id"]] = {
                    "id": row["id"],
                    "usuario_id": row["usuario_id"],
                    "status": row["status"],
                    "total": row["total"],
                    "criado_em": row["criado_em"],
                    "itens": [],
                }
            if row["item_id"] is not None:
                pedido["itens"].append({
                    "produto_id": row["produto_id"],
                    "produto_nome": row["produto_nome"] if row["produto_nome"] is not None else PRODUTO_DESCONHECIDO,
                    "quantidade": row["quantidade"],
                    "preco_unitario": row["preco_unitario"],
                })
        return list(pedidos.values())

    def atualizar_status(self, pedido_id, status):
        db = self.get_db()
        with transaction(db):
            db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))

    def resumo_vendas(self):
        """Totais agregados numa única consulta."""
        row = self.get_db().execute(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COALESCE(SUM(CASE WHEN status = 'pendente' THEN 1 ELSE 0 END), 0) AS pendentes,
                   COALESCE(SUM(CASE WHEN status = 'aprovado' THEN 1 ELSE 0 END), 0) AS aprovados,
                   COALESCE(SUM(CASE WHEN status = 'cancelado' THEN 1 ELSE 0 END), 0) AS cancelados
            FROM pedidos
            """
        ).fetchone()
        return dict(row)

    def contar(self):
        return self.get_db().execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
