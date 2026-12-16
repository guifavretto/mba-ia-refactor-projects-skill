import logging
from flask import jsonify, request
from sqlalchemy import func
from config import DEFAULT_COLOR
from database import db
from middlewares import NotFoundError, ValidationError
from models.category import Category
from models.task import Task
from utils.helpers import is_valid_color

logger = logging.getLogger(__name__)


class CategoryController:
    @classmethod
    def get_categories(cls):
        stmt = (
            db.select(Category, func.count(Task.id).label("task_count"))
            .outerjoin(Task, Task.category_id == Category.id)
            .group_by(Category.id)
            .order_by(Category.id)
        )
        rows = db.session.execute(stmt).all()
        result = []
        for category, task_count in rows:
            cat_data = category.to_dict()
            cat_data["task_count"] = int(task_count)
            result.append(cat_data)
        return jsonify(result), 200

    @classmethod
    def create_category(cls):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("Dados inválidos")

        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("Nome é obrigatório")

        description = data.get("description", "")
        if description is not None and not isinstance(description, str):
            raise ValidationError("Descrição deve ser texto")

        color = data.get("color", DEFAULT_COLOR)
        if not is_valid_color(color):
            raise ValidationError("Cor inválida. Use formato hexadecimal (#RRGGBB)")

        category = Category(
            name=name.strip(),
            description=description,
            color=color,
        )
        db.session.add(category)
        db.session.commit()
        logger.info("Category created category_id=%d", category.id)
        return jsonify(category.to_dict()), 201

    @classmethod
    def update_category(cls, cat_id: int):
        category = db.session.get(Category, cat_id)
        if not category:
            raise NotFoundError("Categoria não encontrada")

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("Dados inválidos")

        if "name" in data:
            if not isinstance(data["name"], str) or not data["name"].strip():
                raise ValidationError("Nome inválido")
            category.name = data["name"].strip()

        if "description" in data:
            if data["description"] is not None and not isinstance(data["description"], str):
                raise ValidationError("Descrição deve ser texto")
            category.description = data["description"]

        if "color" in data:
            if not is_valid_color(data["color"]):
                raise ValidationError("Cor inválida. Use formato hexadecimal (#RRGGBB)")
            category.color = data["color"]

        db.session.commit()
        logger.info("Category updated category_id=%d", category.id)
        return jsonify(category.to_dict()), 200

    @classmethod
    def delete_category(cls, cat_id: int):
        category = db.session.get(Category, cat_id)
        if not category:
            raise NotFoundError("Categoria não encontrada")

        db.session.execute(
            db.update(Task).where(Task.category_id == cat_id).values(category_id=None)
        )
        db.session.delete(category)
        db.session.commit()
        logger.info("Category deleted category_id=%d", cat_id)
        return jsonify({"message": "Categoria deletada"}), 200
