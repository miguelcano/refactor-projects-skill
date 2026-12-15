import logging

from errors import ConflictError, ForbiddenError, NotFoundError, PersistenceError, UnauthorizedError, ValidationError
from models.user import DEFAULT_ROLE, MIN_PASSWORD_LENGTH, ROLES
from utils.validators import is_valid_email, require_json_object

logger = logging.getLogger(__name__)

INVALID_CREDENTIALS_MESSAGE = 'Credenciais inválidas'


def validate_email(email):
    if not is_valid_email(email):
        raise ValidationError('Email inválido')
    return email


def validate_password(password):
    if not isinstance(password, str):
        raise ValidationError('Senha inválida')
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
    return password


def validate_role(role):
    if role not in ROLES:
        raise ValidationError('Role inválido')
    return role


class UserController:
    def __init__(self, user_model, task_model, token_service):
        self.users = user_model
        self.tasks = task_model
        self.tokens = token_service

    def list_users(self):
        """Lista de (usuário, quantidade de tasks)."""
        task_counts = self.tasks.count_by_user()
        return [(user, task_counts.get(user.id, 0)) for user in self.users.list_all()]

    def get_user(self, user_id):
        user = self.users.find(user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')
        return user

    def get_user_with_tasks(self, user_id):
        user = self.get_user(user_id)
        return user, self.tasks.list_for_user(user_id)

    def list_user_tasks(self, user_id):
        self.get_user(user_id)
        return self.tasks.list_for_user(user_id)

    def create_user(self, data):
        data = require_json_object(data)
        name, email, password = data.get('name'), data.get('email'), data.get('password')
        role = data.get('role', DEFAULT_ROLE)

        if not name:
            raise ValidationError('Nome é obrigatório')
        if not email:
            raise ValidationError('Email é obrigatório')
        if not password:
            raise ValidationError('Senha é obrigatória')
        validate_email(email)
        validate_password(password)
        if self.users.find_by_email(email) is not None:
            raise ConflictError('Email já cadastrado')
        validate_role(role)

        user = self.users(name=name, email=email, role=role)
        user.set_password(password)
        user.save('Erro ao criar usuário')
        logger.info('Usuário criado: %s', user.id)
        return user

    def update_user(self, user_id, data):
        user = self.get_user(user_id)
        data = require_json_object(data)

        if 'email' in data:
            validate_email(data['email'])
            existing = self.users.find_by_email(data['email'])
            if existing is not None and existing.id != user_id:
                raise ConflictError('Email já cadastrado')
        if 'password' in data:
            validate_password(data['password'])
        if 'role' in data:
            validate_role(data['role'])
        if 'active' in data and not isinstance(data['active'], bool):
            raise ValidationError('Campo active inválido')

        for field in ('name', 'email', 'role', 'active'):
            if field in data:
                setattr(user, field, data[field])
        if 'password' in data:
            user.set_password(data['password'])
        user.save('Erro ao atualizar')
        return user

    def delete_user(self, user_id):
        user = self.get_user(user_id)
        user.remove_with_tasks(self.tasks, 'Erro ao deletar')
        logger.info('Usuário deletado: %s', user_id)

    def login(self, data):
        data = require_json_object(data)
        email, password = data.get('email'), data.get('password')
        if not email or not password:
            raise ValidationError('Email e senha são obrigatórios')

        user = self.users.find_by_email(email)
        if user is None or not isinstance(password, str) or not user.check_password(password):
            raise UnauthorizedError(INVALID_CREDENTIALS_MESSAGE)
        if not user.active:
            raise ForbiddenError('Usuário inativo')

        if user.has_legacy_password_hash():
            self._upgrade_password_hash(user, password)
        return user, self.tokens.issue(user)

    def _upgrade_password_hash(self, user, password):
        user.set_password(password)
        try:
            user.save('Erro ao atualizar hash de senha')
        except PersistenceError:
            logger.warning('Não foi possível migrar o hash de senha do usuário %s', user.id)
