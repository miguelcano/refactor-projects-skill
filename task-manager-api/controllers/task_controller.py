import logging

from errors import NotFoundError, ValidationError
from models.task import (
    DEFAULT_PRIORITY, DEFAULT_STATUS, DONE_STATUS, PRIORITY_MAX, PRIORITY_MIN, TASK_STATUSES,
    TITLE_MAX_LENGTH, TITLE_MIN_LENGTH,
)
from utils.clock import utcnow
from utils.numbers import percentage
from utils.validators import is_integer, parse_date, parse_int_param, require_json_object

logger = logging.getLogger(__name__)

INVALID_DATE_MESSAGE = 'Formato de data inválido. Use YYYY-MM-DD'


def validate_title(title):
    if not isinstance(title, str):
        raise ValidationError('Título inválido')
    if len(title) < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def validate_status(status):
    if status not in TASK_STATUSES:
        raise ValidationError('Status inválido')
    return status


def validate_priority(priority):
    if not is_integer(priority):
        raise ValidationError('Prioridade inválida')
    if not PRIORITY_MIN <= priority <= PRIORITY_MAX:
        raise ValidationError(f'Prioridade deve ser entre {PRIORITY_MIN} e {PRIORITY_MAX}')
    return priority


class TaskController:
    def __init__(self, task_model, user_model, category_model):
        self.tasks = task_model
        self.users = user_model
        self.categories = category_model

    def list_tasks(self):
        return self.tasks.list_with_relations()

    def get_task(self, task_id):
        task = self.tasks.find(task_id)
        if task is None:
            raise NotFoundError('Task não encontrada')
        return task

    def create_task(self, data):
        data = require_json_object(data)
        title = data.get('title')
        if not title:
            raise ValidationError('Título é obrigatório')

        fields = {
            'title': validate_title(title),
            'description': data.get('description', ''),
            'status': validate_status(data.get('status', DEFAULT_STATUS)),
            'priority': validate_priority(data.get('priority', DEFAULT_PRIORITY)),
            'user_id': data.get('user_id'),
            'category_id': data.get('category_id'),
        }
        self._ensure_references_exist(fields['user_id'], fields['category_id'])
        if data.get('due_date'):
            fields['due_date'] = parse_date(data['due_date'], INVALID_DATE_MESSAGE)
        if data.get('tags'):
            fields['tags'] = self.tasks.join_tags(data['tags'])

        task = self.tasks(**fields).save('Erro ao criar task')
        logger.info('Task criada: %s - %s', task.id, task.title)
        return task

    def update_task(self, task_id, data):
        task = self.get_task(task_id)
        data = require_json_object(data)
        changes = self._validated_changes(data)
        for field, value in changes.items():
            setattr(task, field, value)
        task.updated_at = utcnow()
        task.save('Erro ao atualizar')
        logger.info('Task atualizada: %s', task.id)
        return task

    def delete_task(self, task_id):
        task = self.get_task(task_id)
        task.remove('Erro ao deletar')
        logger.info('Task deletada: %s', task_id)

    def search_tasks(self, text='', status='', priority='', user_id=''):
        return self.tasks.search(
            text=text,
            status=status,
            priority=parse_int_param(priority, 'Prioridade inválida') if priority else None,
            user_id=parse_int_param(user_id, 'user_id inválido') if user_id else None,
        )

    def stats(self):
        by_status = self.tasks.count_by_status()
        total = self.tasks.count()
        return {
            'total': total,
            **{status: by_status.get(status, 0) for status in TASK_STATUSES},
            'overdue': self.tasks.count_overdue(utcnow()),
            'completion_rate': percentage(by_status.get(DONE_STATUS, 0), total),
        }

    def _validated_changes(self, data):
        changes = {}
        if 'title' in data:
            changes['title'] = validate_title(data['title'])
        if 'description' in data:
            changes['description'] = data['description']
        if 'status' in data:
            changes['status'] = validate_status(data['status'])
        if 'priority' in data:
            changes['priority'] = validate_priority(data['priority'])
        if 'user_id' in data:
            self._ensure_references_exist(data['user_id'], None)
            changes['user_id'] = data['user_id']
        if 'category_id' in data:
            self._ensure_references_exist(None, data['category_id'])
            changes['category_id'] = data['category_id']
        if 'due_date' in data:
            due_date = data['due_date']
            changes['due_date'] = parse_date(due_date, INVALID_DATE_MESSAGE) if due_date else None
        if 'tags' in data:
            changes['tags'] = self.tasks.join_tags(data['tags'])
        return changes

    def _ensure_references_exist(self, user_id, category_id):
        if user_id and self.users.find(user_id) is None:
            raise NotFoundError('Usuário não encontrado')
        if category_id and self.categories.find(category_id) is None:
            raise NotFoundError('Categoria não encontrada')
