"""Guard de token administrativo (PB-09): fechado por padrão, comparação em tempo constante."""
import hmac
from functools import wraps

from flask import current_app, request

from src.errors import ForbiddenError, UnauthorizedError

ADMIN_TOKEN_HEADER = "X-Admin-Token"


def require_admin_token(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config.get("ADMIN_TOKEN") or ""
        if not expected:
            raise ForbiddenError("Rota protegida desabilitada (defina ADMIN_TOKEN)")
        provided = request.headers.get(ADMIN_TOKEN_HEADER, "")
        if not hmac.compare_digest(provided.encode(), expected.encode()):
            raise UnauthorizedError("Token administrativo ausente ou inválido")
        return view(*args, **kwargs)

    return wrapper
