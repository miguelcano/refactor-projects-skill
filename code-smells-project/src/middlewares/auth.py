"""Guard dos endpoints administrativos: exige o header X-Admin-Token igual a ADMIN_TOKEN."""
import hmac
from functools import wraps

from flask import current_app, request

from src.errors import ForbiddenError, UnauthorizedError


def require_admin_token(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        esperado = current_app.config.get("ADMIN_TOKEN") or ""
        if not esperado:
            raise ForbiddenError("Endpoint administrativo desabilitado (defina ADMIN_TOKEN)", include_sucesso=True)
        informado = request.headers.get("X-Admin-Token", "")
        if not hmac.compare_digest(informado.encode(), esperado.encode()):
            raise UnauthorizedError("Token administrativo inválido", include_sucesso=True)
        return view(*args, **kwargs)

    return wrapper
