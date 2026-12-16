import hmac
import logging
from flask import current_app, jsonify, request
from database import get_db, reset_db_tables
from middlewares import ForbiddenError
from models import RelatorioModel

logger = logging.getLogger(__name__)


class SystemController:
    @staticmethod
    def index():
        return (
            jsonify(
                {
                    "mensagem": "Bem-vindo à API da Loja",
                    "versao": current_app.config["API_VERSION"],
                    "endpoints": {
                        "produtos": "/produtos",
                        "usuarios": "/usuarios",
                        "pedidos": "/pedidos",
                        "login": "/login",
                        "relatorios": "/relatorios/vendas",
                        "health": "/health",
                    },
                }
            ),
            200,
        )

    @staticmethod
    def health_check():
        counts = RelatorioModel.get_health_counts(get_db())
        return (
            jsonify(
                {
                    "status": "ok",
                    "database": "connected",
                    "counts": counts,
                    "versao": current_app.config["API_VERSION"],
                    "ambiente": current_app.config["APP_ENV"],
                }
            ),
            200,
        )

    @staticmethod
    def reset_database():
        expected_token = current_app.config.get("ADMIN_API_TOKEN", "")
        provided_token = request.headers.get("X-Admin-Token", "")
        is_production = current_app.config.get("APP_ENV") == "production"

        if is_production or not expected_token or not hmac.compare_digest(
            provided_token, expected_token
        ):
            raise ForbiddenError("Operação administrativa não autorizada")

        reset_db_tables(get_db())
        logger.warning("Database reset executed by authorized admin request")
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200
