import re
from datetime import datetime

from errors import ValidationError

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
DATE_FORMAT = '%Y-%m-%d'
INVALID_PAYLOAD_MESSAGE = 'Dados inválidos'


def require_json_object(data, allow_empty=False):
    if not isinstance(data, dict) or (not data and not allow_empty):
        raise ValidationError(INVALID_PAYLOAD_MESSAGE)
    return data


def is_valid_email(value):
    return isinstance(value, str) and EMAIL_PATTERN.match(value) is not None


def is_integer(value):
    return isinstance(value, int) and not isinstance(value, bool)


def parse_date(value, message):
    if not isinstance(value, str):
        raise ValidationError(message)
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError as exc:
        raise ValidationError(message) from exc


def parse_int_param(value, message):
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(message) from exc
