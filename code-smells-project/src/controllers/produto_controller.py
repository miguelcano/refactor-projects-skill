import logging

from src.errors import ConflictError, NotFoundError
from src.validators import validar_filtro_preco, validar_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produto_model):
        self.produtos = produto_model

    def listar(self):
        produtos = self.produtos.listar()
        logger.debug("Listando %d produtos", len(produtos))
        return produtos

    def buscar(self, produto_id):
        produto = self.produtos.buscar_por_id(produto_id)
        if not produto:
            raise NotFoundError("Produto não encontrado", include_sucesso=True)
        return produto

    def pesquisar(self, termo, categoria, preco_min, preco_max):
        return self.produtos.buscar(
            termo or "", categoria or None, validar_filtro_preco(preco_min), validar_filtro_preco(preco_max)
        )

    def criar(self, dados):
        produto = validar_produto(dados)
        produto_id = self.produtos.criar(**produto)
        logger.info("Produto criado com ID: %s", produto_id)
        return produto_id

    def atualizar(self, produto_id, dados):
        if not self.produtos.buscar_por_id(produto_id):
            raise NotFoundError("Produto não encontrado")
        produto = validar_produto(dados)
        self.produtos.atualizar(produto_id, **produto)

    def deletar(self, produto_id):
        if not self.produtos.buscar_por_id(produto_id):
            raise NotFoundError("Produto não encontrado")
        if self.produtos.possui_itens_pedido(produto_id):
            raise ConflictError("Produto possui pedidos vinculados e não pode ser removido", include_sucesso=True)
        self.produtos.deletar(produto_id)
        logger.info("Produto %s deletado", produto_id)
