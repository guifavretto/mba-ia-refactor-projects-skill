import logging
from flask import current_app, jsonify, request
from itsdangerous import URLSafeTimedSerializer
from sqlalchemy import func
from config import MIN_PASSWORD_LENGTH, VALID_ROLES
from database import db
from middlewares import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from models.task import Task
from models.user import User
from utils.helpers import format_date, validate_email

logger = logging.getLogger(__name__)


class UserController:
    @staticmethod
    def _issue_token(user: User) -> str:
        serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        return serializer.dumps(
            {"user_id": user.id, "role": user.role},
            salt=current_app.config["TOKEN_SALT"],
        )

    @classmethod
    def get_users(cls):
        stmt = (
            db.select(User, func.count(Task.id).label("task_count"))
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
        )
        rows = db.session.execute(stmt).all()
        result = []
        for user, task_count in rows:
            user_data = user.to_dict()
            user_data["task_count"] = int(task_count)
            result.append(user_data)
        return jsonify(result), 200

    @classmethod
    def get_user(cls, user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            raise NotFoundError("Usuário não encontrado")

        tasks = db.session.scalars(
            db.select(Task).where(Task.user_id == user_id).order_by(Task.id)
        ).all()
        data = user.to_dict()
        data["tasks"] = [task.to_dict() for task in tasks]
        return jsonify(data), 200

    @classmethod
    def create_user(cls):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("Dados inválidos")

        name = data.get("name")
        email = data.get("email")
        password = data.get("password")
        role = data.get("role", "user")

        if not isinstance(name, str) or not name.strip():
            raise ValidationError("Nome é obrigatório")
        if not isinstance(email, str) or not email.strip():
            raise ValidationError("Email é obrigatório")
        if not isinstance(password, str) or not password:
            raise ValidationError("Senha é obrigatória")

        normalized_email = email.strip().lower()
        if not validate_email(normalized_email):
            raise ValidationError("Email inválido")
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(
                f"Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres"
            )
        if role not in VALID_ROLES:
            raise ValidationError("Role inválido")

        existing = db.session.scalar(
            db.select(User).where(User.email == normalized_email)
        )
        if existing:
            raise ConflictError("Email já cadastrado")

        user = User(
            name=name.strip(),
            email=normalized_email,
            role=role,
        )
        user.set_password(password)

        db.session.add(user)
        db.session.commit()
        logger.info("User created user_id=%d", user.id)
        return jsonify(user.to_dict()), 201

    @classmethod
    def update_user(cls, user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            raise NotFoundError("Usuário não encontrado")

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("Dados inválidos")

        if "name" in data:
            if not isinstance(data["name"], str) or not data["name"].strip():
                raise ValidationError("Nome inválido")
            user.name = data["name"].strip()

        if "email" in data:
            if not isinstance(data["email"], str) or not validate_email(data["email"].strip()):
                raise ValidationError("Email inválido")
            normalized_email = data["email"].strip().lower()
            existing = db.session.scalar(
                db.select(User).where(User.email == normalized_email, User.id != user_id)
            )
            if existing:
                raise ConflictError("Email já cadastrado")
            user.email = normalized_email

        if "password" in data:
            if not isinstance(data["password"], str) or len(data["password"]) < MIN_PASSWORD_LENGTH:
                raise ValidationError("Senha muito curta")
            user.set_password(data["password"])

        if "role" in data:
            if data["role"] not in VALID_ROLES:
                raise ValidationError("Role inválido")
            user.role = data["role"]

        if "active" in data:
            if not isinstance(data["active"], bool):
                raise ValidationError("Campo active deve ser booleano")
            user.active = data["active"]

        db.session.commit()
        logger.info("User updated user_id=%d", user.id)
        return jsonify(user.to_dict()), 200

    @classmethod
    def delete_user(cls, user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            raise NotFoundError("Usuário não encontrado")

        db.session.delete(user)
        db.session.commit()
        logger.info("User deleted user_id=%d", user_id)
        return jsonify({"message": "Usuário deletado com sucesso"}), 200

    @classmethod
    def get_user_tasks(cls, user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            raise NotFoundError("Usuário não encontrado")

        tasks = db.session.scalars(
            db.select(Task).where(Task.user_id == user_id).order_by(Task.id)
        ).all()
        result = [
            {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "status": task.status,
                "priority": task.priority,
                "created_at": format_date(task.created_at),
                "due_date": format_date(task.due_date),
                "overdue": task.is_overdue(),
            }
            for task in tasks
        ]
        return jsonify(result), 200

    @classmethod
    def login(cls):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("Dados inválidos")

        email = data.get("email")
        password = data.get("password")
        if not isinstance(email, str) or not isinstance(password, str) or not email or not password:
            raise ValidationError("Email e senha são obrigatórios")

        user = db.session.scalar(
            db.select(User).where(User.email == email.strip().lower())
        )
        if not user or not user.check_password(password):
            raise UnauthorizedError("Credenciais inválidas")
        if not user.active:
            raise ForbiddenError("Usuário inativo")

        token = cls._issue_token(user)
        logger.info("User logged in user_id=%d", user.id)
        return (
            jsonify(
                {
                    "message": "Login realizado com sucesso",
                    "user": user.to_dict(),
                    "token": token,
                }
            ),
            200,
        )
