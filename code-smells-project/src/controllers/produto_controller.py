"""Casos de uso de produtos."""
import logging

from src.errors import NotFoundError
from src.validators import parse_preco, validar_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produto_model):
        self.produtos = produto_model

    def listar(self):
        produtos = self.produtos.listar()
        logger.info("Listando %d produtos", len(produtos))
        return produtos

    def buscar_por_id(self, produto_id):
        produto = self.produtos.buscar_por_id(produto_id)
        if produto is None:
            raise NotFoundError("Produto não encontrado", with_sucesso=True)
        return produto

    def buscar(self, termo, categoria, preco_min, preco_max):
        return self.produtos.buscar(termo or "", categoria or None, parse_preco(preco_min), parse_preco(preco_max))

    def criar(self, dados):
        produto = validar_produto(dados)
        produto_id = self.produtos.criar(**produto)
        logger.info("Produto criado com ID: %s", produto_id)
        return produto_id

    def atualizar(self, produto_id, dados):
        if self.produtos.buscar_por_id(produto_id) is None:
            raise NotFoundError("Produto não encontrado")
        produto = validar_produto(dados)
        self.produtos.atualizar(produto_id, **produto)

    def deletar(self, produto_id):
        if self.produtos.buscar_por_id(produto_id) is None:
            raise NotFoundError("Produto não encontrado")
        self.produtos.deletar(produto_id)
        logger.info("Produto %s deletado", produto_id)
