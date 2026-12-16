import logging
import re
from flask import current_app, jsonify, request
from itsdangerous import URLSafeTimedSerializer
from config import MIN_PASSWORD_LENGTH
from database import get_db
from middlewares import ConflictError, NotFoundError, UnauthorizedError, ValidationError
from models import UsuarioModel

logger = logging.getLogger(__name__)
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


class UsuarioController:
    @staticmethod
    def _issue_token(usuario: dict) -> str:
        serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        return serializer.dumps(
            {"user_id": usuario["id"], "tipo": usuario["tipo"]},
            salt=current_app.config["TOKEN_SALT"],
        )

    @classmethod
    def listar_usuarios(cls):
        usuarios = UsuarioModel.list_all(get_db())
        return jsonify({"dados": usuarios, "sucesso": True}), 200

    @classmethod
    def buscar_usuario(cls, usuario_id: int):
        usuario = UsuarioModel.get_by_id(get_db(), usuario_id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return jsonify({"dados": usuario, "sucesso": True}), 200

    @classmethod
    def criar_usuario(cls):
        dados = request.get_json(silent=True)
        if not isinstance(dados, dict):
            raise ValidationError("Dados inválidos")

        nome = dados.get("nome", "")
        email = dados.get("email", "")
        senha = dados.get("senha", "")

        if not isinstance(nome, str) or not isinstance(email, str) or not isinstance(senha, str):
            raise ValidationError("Nome, email e senha devem ser textos válidos")

        nome = nome.strip()
        email = email.strip().lower()

        if not nome or not email or not senha:
            raise ValidationError("Nome, email e senha são obrigatórios")
        if not EMAIL_REGEX.match(email):
            raise ValidationError("Email inválido")
        if len(senha) < MIN_PASSWORD_LENGTH:
            raise ValidationError(
                f"Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres"
            )

        conn = get_db()
        if UsuarioModel.email_exists(conn, email):
            raise ConflictError("Email já cadastrado")

        usuario_id = UsuarioModel.create(conn, nome, email, senha)
        logger.info("User created usuario_id=%d", usuario_id)
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @classmethod
    def login(cls):
        dados = request.get_json(silent=True)
        if not isinstance(dados, dict):
            raise ValidationError("Dados inválidos")

        email = dados.get("email", "")
        senha = dados.get("senha", "")
        if not isinstance(email, str) or not isinstance(senha, str) or not email or not senha:
            raise ValidationError("Email e senha são obrigatórios")

        usuario = UsuarioModel.authenticate(get_db(), email.strip().lower(), senha)
        if not usuario:
            logger.warning("Failed login attempt")
            raise UnauthorizedError("Email ou senha inválidos")

        token = cls._issue_token(usuario)
        logger.info("User authenticated usuario_id=%d", usuario["id"])
        return (
            jsonify(
                {
                    "dados": usuario,
                    "token": token,
                    "sucesso": True,
                    "mensagem": "Login OK",
                }
            ),
            200,
        )
