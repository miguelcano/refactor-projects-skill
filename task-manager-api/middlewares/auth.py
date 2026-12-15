import hmac
from functools import wraps

from flask import current_app, request

from errors import ForbiddenError, UnauthorizedError

ADMIN_TOKEN_HEADER = 'X-Admin-Token'


def require_admin_token(view):
    """Guard das rotas administrativas: fechado por padrão.

    ADMIN_TOKEN não configurado -> 403; header ausente ou diferente -> 401.
    """
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config.get('ADMIN_TOKEN')
        if not expected:
            raise ForbiddenError('Rota administrativa desabilitada (defina ADMIN_TOKEN)')
        provided = request.headers.get(ADMIN_TOKEN_HEADER, '')
        if not hmac.compare_digest(provided.encode(), expected.encode()):
            raise UnauthorizedError('Token administrativo ausente ou inválido')
        return view(*args, **kwargs)
    return wrapper
