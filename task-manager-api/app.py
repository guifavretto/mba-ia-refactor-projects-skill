import logging
from typing import Any
from flask import Flask
from flask_cors import CORS
from config import Settings
from database import db
from middlewares import register_error_handlers
from routes.category_routes import category_bp
from routes.report_routes import report_bp
from routes.system_routes import system_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def create_app(config_overrides: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Settings)
    if config_overrides:
        app.config.update(config_overrides)

    CORS(app, resources={r"/*": {"origins": app.config.get("CORS_ORIGINS", "*")}})
    db.init_app(app)

    register_error_handlers(app)

    app.register_blueprint(system_bp)
    app.register_blueprint(task_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(category_bp)
    app.register_blueprint(report_bp)

    with app.app_context():
        db.create_all()

    return app


if __name__ == "__main__":
    application = create_app()
    logger.info(
        "Starting Task Manager API on http://%s:%s (env=%s)",
        application.config["HOST"],
        application.config["PORT"],
        application.config["APP_ENV"],
    )
    application.run(
        host=application.config["HOST"],
        port=application.config["PORT"],
        debug=application.config["DEBUG"],
    )
