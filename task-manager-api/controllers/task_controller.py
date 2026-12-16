import logging
from flask import jsonify, request
from sqlalchemy import case, func, or_
from sqlalchemy.orm import joinedload
from config import (
    DEFAULT_PRIORITY,
    MAX_PRIORITY,
    MAX_TITLE_LENGTH,
    MIN_PRIORITY,
    MIN_TITLE_LENGTH,
)
from database import db
from middlewares import NotFoundError, ValidationError
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import calculate_percentage, normalize_tags, parse_date, utc_now

logger = logging.getLogger(__name__)


class TaskController:
    @staticmethod
    def _validate_and_apply_fields(task: Task, data: dict, is_create: bool) -> None:
        if is_create or "title" in data:
            title = data.get("title")
            if not isinstance(title, str) or not title.strip():
                raise ValidationError("Título é obrigatório")
            cleaned_title = title.strip()
            if len(cleaned_title) < MIN_TITLE_LENGTH:
                raise ValidationError("Título muito curto")
            if len(cleaned_title) > MAX_TITLE_LENGTH:
                raise ValidationError("Título muito longo")
            task.title = cleaned_title

        if is_create or "description" in data:
            description = data.get("description", "")
            if description is not None and not isinstance(description, str):
                raise ValidationError("Descrição deve ser texto")
            task.description = description

        if is_create or "status" in data:
            status = data.get("status", "pending")
            if not isinstance(status, str) or not Task.validate_status(status):
                raise ValidationError("Status inválido")
            task.status = status

        if is_create or "priority" in data:
            priority = data.get("priority", DEFAULT_PRIORITY)
            if not Task.validate_priority(priority):
                raise ValidationError(
                    f"Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}"
                )
            task.priority = priority

        if is_create or "user_id" in data:
            user_id = data.get("user_id")
            if user_id is not None:
                if isinstance(user_id, bool) or not isinstance(user_id, int):
                    raise ValidationError("user_id inválido")
                if db.session.get(User, user_id) is None:
                    raise NotFoundError("Usuário não encontrado")
            task.user_id = user_id

        if is_create or "category_id" in data:
            category_id = data.get("category_id")
            if category_id is not None:
                if isinstance(category_id, bool) or not isinstance(category_id, int):
                    raise ValidationError("category_id inválido")
                if db.session.get(Category, category_id) is None:
                    raise NotFoundError("Categoria não encontrada")
            task.category_id = category_id

        if "due_date" in data:
            raw_due_date = data.get("due_date")
            if raw_due_date:
                parsed = parse_date(raw_due_date)
                if parsed is None:
                    raise ValidationError("Formato de data inválido. Use YYYY-MM-DD")
                task.due_date = parsed
            else:
                task.due_date = None

        if "tags" in data:
            raw_tags = data.get("tags")
            if raw_tags is not None and not isinstance(raw_tags, (list, str)):
                raise ValidationError("Tags devem ser lista ou texto")
            task.tags = normalize_tags(raw_tags)

    @classmethod
    def get_tasks(cls):
        stmt = (
            db.select(Task)
            .options(joinedload(Task.user), joinedload(Task.category))
            .order_by(Task.id)
        )
        tasks = db.session.scalars(stmt).all()
        result = [
            task.to_dict(include_overdue=True, include_relations=True)
            for task in tasks
        ]
        return jsonify(result), 200

    @classmethod
    def get_task(cls, task_id: int):
        task = db.session.get(Task, task_id)
        if not task:
            raise NotFoundError("Task não encontrada")
        return jsonify(task.to_dict(include_overdue=True)), 200

    @classmethod
    def create_task(cls):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("Dados inválidos")

        task = Task()
        cls._validate_and_apply_fields(task, data, is_create=True)

        db.session.add(task)
        db.session.commit()
        logger.info("Task created task_id=%d", task.id)
        return jsonify(task.to_dict()), 201

    @classmethod
    def update_task(cls, task_id: int):
        task = db.session.get(Task, task_id)
        if not task:
            raise NotFoundError("Task não encontrada")

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("Dados inválidos")

        cls._validate_and_apply_fields(task, data, is_create=False)
        task.updated_at = utc_now()
        db.session.commit()
        logger.info("Task updated task_id=%d", task.id)
        return jsonify(task.to_dict()), 200

    @classmethod
    def delete_task(cls, task_id: int):
        task = db.session.get(Task, task_id)
        if not task:
            raise NotFoundError("Task não encontrada")

        db.session.delete(task)
        db.session.commit()
        logger.info("Task deleted task_id=%d", task_id)
        return jsonify({"message": "Task deletada com sucesso"}), 200

    @classmethod
    def search_tasks(cls):
        query_text = request.args.get("q", "").strip()
        status = request.args.get("status", "").strip()
        priority_raw = request.args.get("priority", "").strip()
        user_id_raw = request.args.get("user_id", "").strip()

        stmt = db.select(Task)

        if query_text:
            like_pattern = f"%{query_text}%"
            stmt = stmt.where(
                or_(
                    Task.title.like(like_pattern),
                    Task.description.like(like_pattern),
                )
            )
        if status:
            if not Task.validate_status(status):
                raise ValidationError("Status inválido")
            stmt = stmt.where(Task.status == status)
        if priority_raw:
            try:
                priority = int(priority_raw)
            except ValueError as exc:
                raise ValidationError("Parâmetro priority deve ser um inteiro") from exc
            stmt = stmt.where(Task.priority == priority)
        if user_id_raw:
            try:
                user_id = int(user_id_raw)
            except ValueError as exc:
                raise ValidationError("Parâmetro user_id deve ser um inteiro") from exc
            stmt = stmt.where(Task.user_id == user_id)

        tasks = db.session.scalars(stmt.order_by(Task.id)).all()
        return jsonify([task.to_dict() for task in tasks]), 200

    @classmethod
    def task_stats(cls):
        now = utc_now()
        row = db.session.execute(
            db.select(
                func.count(Task.id).label("total"),
                func.sum(case((Task.status == "pending", 1), else_=0)).label("pending"),
                func.sum(case((Task.status == "in_progress", 1), else_=0)).label("in_progress"),
                func.sum(case((Task.status == "done", 1), else_=0)).label("done"),
                func.sum(case((Task.status == "cancelled", 1), else_=0)).label("cancelled"),
                func.sum(
                    case(
                        (
                            (Task.due_date.is_not(None))
                            & (Task.due_date < now)
                            & (Task.status.notin_(("done", "cancelled"))),
                            1,
                        ),
                        else_=0,
                    )
                ).label("overdue"),
            )
        ).one()

        total = int(row.total or 0)
        done = int(row.done or 0)

        return (
            jsonify(
                {
                    "total": total,
                    "pending": int(row.pending or 0),
                    "in_progress": int(row.in_progress or 0),
                    "done": done,
                    "cancelled": int(row.cancelled or 0),
                    "overdue": int(row.overdue or 0),
                    "completion_rate": calculate_percentage(done, total),
                }
            ),
            200,
        )
