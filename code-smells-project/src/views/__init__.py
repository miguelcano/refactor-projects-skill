from src.views.admin_routes import create_admin_routes
from src.views.pedido_routes import create_pedido_routes
from src.views.produto_routes import create_produto_routes
from src.views.relatorio_routes import create_relatorio_routes
from src.views.system_routes import create_system_routes
from src.views.usuario_routes import create_usuario_routes

__all__ = [
    "create_admin_routes",
    "create_pedido_routes",
    "create_produto_routes",
    "create_relatorio_routes",
    "create_system_routes",
    "create_usuario_routes",
]
