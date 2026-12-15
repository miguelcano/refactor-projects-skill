"""Casos de uso de usuários e autenticação."""
import logging

from src.errors import NotFoundError, UnauthorizedError
from src.validators import validar_login, validar_usuario

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuario_model):
        self.usuarios = usuario_model

    def listar(self):
        return self.usuarios.listar()

    def buscar_por_id(self, usuario_id):
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, dados):
        nome, email, senha = validar_usuario(dados)
        usuario_id = self.usuarios.criar(nome, email, senha)
        logger.info("Usuário criado: id=%s", usuario_id)
        return usuario_id

    def login(self, dados):
        email, senha = validar_login(dados)
        usuario = self.usuarios.autenticar(email, senha)
        if usuario is None:
            logger.info("Falha de login")
            raise UnauthorizedError("Email ou senha inválidos", with_sucesso=True)
        logger.info("Login bem-sucedido: id=%s", usuario["id"])
        return usuario
