"""Composition root: monta configuração, banco, controllers, rotas e middlewares."""
import logging

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

from config import Settings
from controllers import CategoryController, ReportController, TaskController, UserController
from database import db
from middlewares import register_error_handlers
from models import Category, Task, User
from routes.category_routes import create_category_blueprint
from routes.health_routes import create_health_blueprint
from routes.report_routes import create_report_blueprint
from routes.task_routes import create_task_blueprint
from routes.user_routes import create_user_blueprint
from services.token_service import TokenService

logger = logging.getLogger(__name__)


def create_app(settings):
    logging.basicConfig(level=settings.log_level, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    if settings.secret_key_generated:
        logger.warning('SECRET_KEY não definida; usando chave efêmera de desenvolvimento')
    if not settings.admin_token:
        logger.warning('ADMIN_TOKEN não definido; rotas administrativas responderão 403')

    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=settings.database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=settings.secret_key,
        ADMIN_TOKEN=settings.admin_token,
    )
    CORS(app, origins=list(settings.cors_origins))
    db.init_app(app)

    token_service = TokenService(settings.secret_key)
    app.register_blueprint(create_health_blueprint())
    app.register_blueprint(create_task_blueprint(TaskController(Task, User, Category)))
    app.register_blueprint(create_user_blueprint(UserController(User, Task, token_service)))
    app.register_blueprint(create_report_blueprint(ReportController(Task, User, Category)))
    app.register_blueprint(create_category_blueprint(CategoryController(Category, Task)))
    register_error_handlers(app)

    with app.app_context():
        db.create_all()
    return app


load_dotenv()
settings = Settings.from_env()
app = create_app(settings)

if __name__ == '__main__':
    app.run(host=settings.host, port=settings.port, debug=settings.debug)
