"""Composition root: cria config, banco, models, serviços, controllers, rotas e middlewares."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config import load_settings
from src.controllers.admin_controller import AdminController
from src.controllers.health_controller import HealthController
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.usuario_controller import UsuarioController
from src.database import get_db, register_database
from src.middlewares.error_handler import register_error_handlers
from src.models.admin_model import AdminModel
from src.models.pedido_model import PedidoModel
from src.models.produto_model import ProdutoModel
from src.models.usuario_model import UsuarioModel
from src.services.notification_service import NotificationService
from src.views.admin_routes import create_admin_routes
from src.views.pedido_routes import create_pedido_routes
from src.views.produto_routes import create_produto_routes
from src.views.relatorio_routes import create_relatorio_routes
from src.views.system_routes import create_system_routes
from src.views.usuario_routes import create_usuario_routes


def configure_logging(debug=False):
    logging.basicConfig(
        level=logging.DEBUG if debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def create_app(settings=None):
    settings = settings or load_settings()
    app = Flask(__name__)
    app.config.from_object(settings)
    CORS(app, origins=settings.CORS_ORIGINS)

    register_database(app)

    produto_model = ProdutoModel(get_db)
    usuario_model = UsuarioModel(get_db)
    pedido_model = PedidoModel(get_db)
    admin_model = AdminModel(get_db, settings.DATABASE_PATH)

    app.register_blueprint(create_produto_routes(ProdutoController(produto_model)))
    app.register_blueprint(create_usuario_routes(UsuarioController(usuario_model)))
    app.register_blueprint(create_pedido_routes(PedidoController(pedido_model, NotificationService())))
    app.register_blueprint(create_relatorio_routes(RelatorioController(pedido_model)))
    app.register_blueprint(create_admin_routes(AdminController(admin_model)))
    app.register_blueprint(create_system_routes(HealthController(admin_model)))

    register_error_handlers(app)
    return app
