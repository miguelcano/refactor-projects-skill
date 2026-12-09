"""Validação de entrada única para create e update (lança ValidationError)."""
import re
from datetime import datetime

from errors import ValidationError
from models.category import DEFAULT_COLOR
from models.task import (
    DEFAULT_PRIORITY, DEFAULT_STATUS, DUE_DATE_FORMAT, PRIORITY_MAX, PRIORITY_MIN,
    TASK_STATUSES, TITLE_MAX_LENGTH, TITLE_MIN_LENGTH,
)
from models.user import DEFAULT_ROLE, PASSWORD_MIN_LENGTH, USER_ROLES

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9-]+(\.[a-zA-Z0-9-]+)+$')
COLOR_PATTERN = re.compile(r'^#[0-9a-fA-F]{6}$')


def require_payload(data):
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def parse_int_param(raw, message):
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise ValidationError(message) from None


# ---------------------------------------------------------------- tasks
def _validate_title(title):
    if not isinstance(title, str):
        raise ValidationError('Título é obrigatório')
    if len(title) < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def _validate_description(description):
    if description is not None and not isinstance(description, str):
        raise ValidationError('Descrição inválida')
    return description


def _validate_status(status):
    if status not in TASK_STATUSES:
        raise ValidationError('Status inválido')
    return status


def _validate_priority(priority):
    if not _is_int(priority) or not PRIORITY_MIN <= priority <= PRIORITY_MAX:
        raise ValidationError(f'Prioridade deve ser entre {PRIORITY_MIN} e {PRIORITY_MAX}')
    return priority


def _validate_reference(value, message):
    if not value:
        return None
    if not _is_int(value):
        raise ValidationError(message)
    return value


def _validate_due_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, DUE_DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError('Formato de data inválido. Use YYYY-MM-DD') from None


def _validate_tags(tags):
    if tags is None or isinstance(tags, str):
        return tags
    if isinstance(tags, list) and all(isinstance(tag, str) for tag in tags):
        return ','.join(tags)
    raise ValidationError('Tags inválidas')


_TASK_FIELD_VALIDATORS = {
    'title': _validate_title,
    'description': _validate_description,
    'status': _validate_status,
    'priority': _validate_priority,
    'user_id': lambda value: _validate_reference(value, 'user_id inválido'),
    'category_id': lambda value: _validate_reference(value, 'category_id inválido'),
    'due_date': _validate_due_date,
    'tags': _validate_tags,
}


def validate_task_create(data):
    require_payload(data)
    if not data.get('title'):
        raise ValidationError('Título é obrigatório')
    payload = {
        'title': data.get('title'),
        'description': data.get('description', ''),
        'status': data.get('status', DEFAULT_STATUS),
        'priority': data.get('priority', DEFAULT_PRIORITY),
        'user_id': data.get('user_id'),
        'category_id': data.get('category_id'),
        'due_date': data.get('due_date'),
        'tags': data.get('tags') or None,
    }
    return {field: _TASK_FIELD_VALIDATORS[field](value) for field, value in payload.items()}


def validate_task_update(data):
    require_payload(data)
    return {field: validator(data[field])
            for field, validator in _TASK_FIELD_VALIDATORS.items() if field in data}


# ---------------------------------------------------------------- users
def _validate_name(name):
    if not isinstance(name, str) or not name.strip():
        raise ValidationError('Nome é obrigatório')
    return name


def _validate_email(email):
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email):
        raise ValidationError('Email inválido')
    return email


def _validate_password(password, message):
    if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
        raise ValidationError(message)
    return password


def _validate_role(role):
    if role not in USER_ROLES:
        raise ValidationError('Role inválido')
    return role


def _validate_active(active):
    if not isinstance(active, bool):
        raise ValidationError('Campo active deve ser booleano')
    return active


def validate_user_create(data):
    require_payload(data)
    for field, message in (('name', 'Nome é obrigatório'),
                           ('email', 'Email é obrigatório'),
                           ('password', 'Senha é obrigatória')):
        if not data.get(field):
            raise ValidationError(message)
    return {
        'name': _validate_name(data['name']),
        'email': _validate_email(data['email']),
        'password': _validate_password(
            data['password'], f'Senha deve ter no mínimo {PASSWORD_MIN_LENGTH} caracteres'),
        'role': data.get('role', DEFAULT_ROLE),
    }


def validate_user_update(data):
    require_payload(data)
    validators = {
        'name': _validate_name,
        'email': _validate_email,
        'password': lambda value: _validate_password(value, 'Senha muito curta'),
        'role': _validate_role,
        'active': _validate_active,
    }
    return {field: validator(data[field]) for field, validator in validators.items() if field in data}


def validate_role(role):
    return _validate_role(role)


def validate_login(data):
    require_payload(data)
    email, password = data.get('email'), data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    if not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError('Email e senha são obrigatórios')
    return email, password


# ---------------------------------------------------------------- categories
def _validate_color(color):
    if not isinstance(color, str) or not COLOR_PATTERN.match(color):
        raise ValidationError('Cor inválida. Use o formato #RRGGBB')
    return color


def validate_category_create(data):
    require_payload(data)
    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    return {
        'name': _validate_name(data['name']),
        'description': _validate_description(data.get('description', '')),
        'color': _validate_color(data.get('color', DEFAULT_COLOR)),
    }


def validate_category_update(data):
    require_payload(data)
    validators = {
        'name': _validate_name,
        'description': _validate_description,
        'color': _validate_color,
    }
    return {field: validator(data[field]) for field, validator in validators.items() if field in data}
