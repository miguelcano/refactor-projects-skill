import logging

from src.errors import AppError, ConflictError, NotFoundError
from src.validators import validar_login, validar_usuario

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuario_model):
        self.usuarios = usuario_model

    def listar(self):
        return self.usuarios.listar()

    def buscar(self, usuario_id):
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, dados):
        nome, email, senha = validar_usuario(dados)
        if self.usuarios.email_existe(email):
            raise ConflictError("Email já cadastrado")
        usuario_id = self.usuarios.criar(nome, email, senha)
        logger.info("Usuário criado: id=%s", usuario_id)
        return usuario_id

    def login(self, dados):
        email, senha = validar_login(dados)
        usuario = self.usuarios.autenticar(email, senha)
        if not usuario:
            logger.info("Tentativa de login falhou")
            raise AppError("Email ou senha inválidos", status_code=401, include_sucesso=True)
        logger.info("Login bem-sucedido: id=%s", usuario["id"])
        return usuario
