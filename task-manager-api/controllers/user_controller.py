import logging

from database import commit, db
from errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from models.task import Task
from models.user import User
from utils.clock import utcnow
from utils.validators import validate_login, validate_role, validate_user_create, validate_user_update

logger = logging.getLogger(__name__)


class UserController:
    def __init__(self, token_service):
        self.tokens = token_service

    @staticmethod
    def _get_or_404(user_id):
        user = User.get_by_id(user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')
        return user

    @staticmethod
    def _ensure_email_available(email, current_user_id=None):
        existing = User.get_by_email(email)
        if existing is not None and existing.id != current_user_id:
            raise ConflictError('Email já cadastrado')

    def list_users(self):
        return [{**user.to_dict(), 'task_count': total}
                for user, total, _done in User.list_with_task_stats()]

    def get_user(self, user_id):
        user = self._get_or_404(user_id)
        return {**user.to_dict(), 'tasks': [task.to_dict() for task in Task.list_by_user(user_id)]}

    def create_user(self, data):
        fields = validate_user_create(data)
        self._ensure_email_available(fields['email'])
        validate_role(fields['role'])
        user = User(name=fields['name'], email=fields['email'], role=fields['role'])
        user.set_password(fields['password'])
        db.session.add(user)
        commit('Erro ao criar usuário')
        logger.info('Usuário criado: %s', user.id)
        return user.to_dict()

    def update_user(self, user_id, data):
        user = self._get_or_404(user_id)
        fields = validate_user_update(data)
        if 'email' in fields:
            self._ensure_email_available(fields['email'], current_user_id=user_id)
        password = fields.pop('password', None)
        for name, value in fields.items():
            setattr(user, name, value)
        if password is not None:
            user.set_password(password)
        commit('Erro ao atualizar')
        return user.to_dict()

    def delete_user(self, user_id):
        user = self._get_or_404(user_id)
        db.session.delete(user)  # tasks do usuário removidas em cascata na mesma transação
        commit('Erro ao deletar')
        logger.info('Usuário deletado: %s', user_id)

    def list_user_tasks(self, user_id):
        self._get_or_404(user_id)
        now = utcnow()
        return [task.to_user_task_dict(now) for task in Task.list_by_user(user_id)]

    def login(self, data):
        email, password = validate_login(data)
        user = User.get_by_email(email)
        if user is None or not user.check_password(password):
            raise UnauthorizedError('Credenciais inválidas')
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        if user.needs_rehash():
            user.set_password(password)
            commit('Erro ao atualizar')
        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': self.tokens.generate(user.id),
        }
