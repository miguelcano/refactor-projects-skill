"""Entry point e composition root: monta config, banco, serviços, controllers, rotas e error handlers."""
import logging

from flask import Flask
from flask_cors import CORS

from config import Settings
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import create_category_blueprint
from routes.health_routes import create_health_blueprint
from routes.report_routes import create_report_blueprint
from routes.task_routes import create_task_blueprint
from routes.user_routes import create_user_blueprint
from services.notification_service import NotificationService
from services.token_service import TokenService


def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)
    logging.basicConfig(level=app.config['LOG_LEVEL'],
                        format='%(asctime)s %(levelname)s %(name)s: %(message)s')

    CORS(app, origins=app.config['CORS_ORIGINS'])
    db.init_app(app)

    notifier = NotificationService.from_config(app.config)
    tokens = TokenService(app.config['SECRET_KEY'], app.config['TOKEN_MAX_AGE_SECONDS'])

    app.register_blueprint(create_health_blueprint())
    app.register_blueprint(create_task_blueprint(TaskController(notifier)))
    app.register_blueprint(create_user_blueprint(UserController(tokens)))
    app.register_blueprint(create_category_blueprint(CategoryController()))
    app.register_blueprint(create_report_blueprint(ReportController()))
    register_error_handlers(app)

    with app.app_context():
        import models  # noqa: F401  (registra as tabelas no metadata)
        db.create_all()

    return app


if __name__ == '__main__':
    application = create_app()
    application.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
