from src.middlewares.auth import require_admin_token
from src.middlewares.error_handler import register_error_handlers

__all__ = ["register_error_handlers", "require_admin_token"]
