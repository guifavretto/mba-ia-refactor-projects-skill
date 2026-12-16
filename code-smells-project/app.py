import logging
from typing import Any
from flask import Flask
from flask_cors import CORS
from config import Settings
from controllers import PedidoController
from database import close_db, init_db
from middlewares import register_error_handlers
from routes import (
    create_pedido_blueprint,
    produto_bp,
    relatorio_bp,
    system_bp,
    usuario_bp,
)
from services import NotificationService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def create_app(config_overrides: dict[str, Any] | None = None, seed_db: bool = True) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Settings)
    if config_overrides:
        app.config.update(config_overrides)

    cors_origins = app.config.get("CORS_ORIGINS", "*")
    CORS(app, resources={r"/*": {"origins": cors_origins}})

    init_db(app.config["DATABASE_PATH"], seed=seed_db)
    app.teardown_appcontext(close_db)

    register_error_handlers(app)

    pedido_controller = PedidoController(notifier=NotificationService())

    app.register_blueprint(system_bp)
    app.register_blueprint(produto_bp)
    app.register_blueprint(usuario_bp)
    app.register_blueprint(create_pedido_blueprint(pedido_controller))
    app.register_blueprint(relatorio_bp)

    return app


if __name__ == "__main__":
    application = create_app()
    logger.info(
        "Starting Loja API on http://%s:%s (env=%s)",
        application.config["HOST"],
        application.config["PORT"],
        application.config["APP_ENV"],
    )
    application.run(
        host=application.config["HOST"],
        port=application.config["PORT"],
        debug=application.config["DEBUG"],
    )
