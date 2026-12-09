"""Composition root: monta config, banco, models, controllers, rotas e middlewares."""
from flask import Flask
from flask_cors import CORS

from src.config import load_settings
from src.controllers import (
    AdminController,
    HealthController,
    PedidoController,
    ProdutoController,
    RelatorioController,
    UsuarioController,
)
from src.database import close_db, get_db, init_db
from src.middlewares import register_error_handlers
from src.models import AdminModel, PedidoModel, ProdutoModel, UsuarioModel
from src.services import NotificationService
from src.views import (
    create_admin_routes,
    create_pedido_routes,
    create_produto_routes,
    create_relatorio_routes,
    create_system_routes,
    create_usuario_routes,
)


def create_app(settings=None):
    settings = settings or load_settings()

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.SECRET_KEY,
        DEBUG=settings.DEBUG,
        DATABASE_PATH=settings.DATABASE_PATH,
        ADMIN_TOKEN=settings.ADMIN_TOKEN,
    )
    CORS(app, origins=settings.CORS_ORIGINS)

    init_db(settings.DATABASE_PATH, settings.SEED_ADMIN_PASSWORD)
    app.teardown_appcontext(close_db)

    produto_model = ProdutoModel(get_db)
    usuario_model = UsuarioModel(get_db)
    pedido_model = PedidoModel(get_db)
    admin_model = AdminModel(get_db)

    app.register_blueprint(create_system_routes(
        HealthController(produto_model, usuario_model, pedido_model, settings), settings.API_VERSION
    ))
    app.register_blueprint(create_produto_routes(ProdutoController(produto_model)))
    app.register_blueprint(create_usuario_routes(UsuarioController(usuario_model)))
    app.register_blueprint(create_pedido_routes(PedidoController(pedido_model, NotificationService())))
    app.register_blueprint(create_relatorio_routes(RelatorioController(pedido_model)))
    app.register_blueprint(create_admin_routes(AdminController(admin_model)))

    register_error_handlers(app)
    return app
