import logging

from database import commit, db
from errors import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.clock import utcnow
from utils.numbers import calculate_percentage
from utils.validators import parse_int_param, validate_task_create, validate_task_update

logger = logging.getLogger(__name__)


class TaskController:
    def __init__(self, notifier):
        self.notifier = notifier

    def _get_or_404(self, task_id):
        task = Task.get_by_id(task_id)
        if task is None:
            raise NotFoundError('Task não encontrada')
        return task

    @staticmethod
    def _ensure_references(fields):
        if fields.get('user_id') and User.get_by_id(fields['user_id']) is None:
            raise NotFoundError('Usuário não encontrado')
        if fields.get('category_id') and Category.get_by_id(fields['category_id']) is None:
            raise NotFoundError('Categoria não encontrada')

    def list_tasks(self):
        now = utcnow()
        return [task.to_list_item_dict(now) for task in Task.list_with_relations()]

    def get_task(self, task_id):
        return self._get_or_404(task_id).to_detail_dict()

    def create_task(self, data):
        fields = validate_task_create(data)
        self._ensure_references(fields)
        task = Task()
        task.apply(fields)
        db.session.add(task)
        commit('Erro ao criar task')
        logger.info('Task criada: %s - %s', task.id, task.title)
        self._notify_assignment(task)
        return task.to_dict()

    def update_task(self, task_id, data):
        task = self._get_or_404(task_id)
        fields = validate_task_update(data)
        self._ensure_references(fields)
        previous_user_id = task.user_id
        task.apply(fields)
        task.updated_at = utcnow()
        commit('Erro ao atualizar')
        logger.info('Task atualizada: %s', task.id)
        if task.user_id != previous_user_id:
            self._notify_assignment(task)
        return task.to_dict()

    def delete_task(self, task_id):
        task = self._get_or_404(task_id)
        db.session.delete(task)
        commit('Erro ao deletar')
        logger.info('Task deletada: %s', task_id)

    def search_tasks(self, args):
        priority = args.get('priority', '')
        user_id = args.get('user_id', '')
        tasks = Task.search(
            text=args.get('q', ''),
            status=args.get('status', ''),
            priority=parse_int_param(priority, 'Prioridade inválida') if priority else None,
            user_id=parse_int_param(user_id, 'user_id inválido') if user_id else None,
        )
        return [task.to_dict() for task in tasks]

    def stats(self):
        by_status = Task.count_by_status()
        total = Task.count()
        return {
            'total': total,
            **by_status,
            'overdue': len(Task.list_overdue(utcnow())),
            'completion_rate': calculate_percentage(by_status['done'], total),
        }

    def _notify_assignment(self, task):
        if task.user is not None:
            self.notifier.notify_task_assigned(task.user, task)
