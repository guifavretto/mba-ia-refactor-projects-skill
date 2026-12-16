import os
import secrets

VALID_PRODUCT_CATEGORIES = (
    "informatica",
    "moveis",
    "vestuario",
    "geral",
    "eletronicos",
    "livros",
)
VALID_ORDER_STATUSES = (
    "pendente",
    "aprovado",
    "enviado",
    "entregue",
    "cancelado",
)
VALID_USER_ROLES = ("cliente", "admin")

MIN_PRODUCT_NAME_LENGTH = 2
MAX_PRODUCT_NAME_LENGTH = 200
MIN_PASSWORD_LENGTH = 6

DISCOUNT_TIERS = (
    (10_000.0, 0.10),
    (5_000.0, 0.05),
    (1_000.0, 0.02),
)


class Settings:
    API_VERSION = "1.0.0"
    APP_ENV = os.getenv("APP_ENV", "development")
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    DATABASE_PATH = os.getenv("DATABASE_PATH", "loja.db")
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
    ADMIN_API_TOKEN = os.getenv("ADMIN_API_TOKEN", "")
    TOKEN_SALT = "loja-auth-token"
    TOKEN_MAX_AGE_SECONDS = int(os.getenv("TOKEN_MAX_AGE_SECONDS", "3600"))
