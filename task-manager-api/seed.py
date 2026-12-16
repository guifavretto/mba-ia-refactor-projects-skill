"""Script para popular o banco com dados iniciais."""
from datetime import timedelta
from sqlalchemy import func
from app import create_app
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import utc_now


def seed_data(app=None) -> None:
    application = app or create_app()
    with application.app_context():
        db.session.execute(db.delete(Task))
        db.session.execute(db.delete(User))
        db.session.execute(db.delete(Category))
        db.session.commit()

        seed_users = [
            ("João Silva", "joao@email.com", "1234", "admin"),
            ("Maria Santos", "maria@email.com", "abcd", "user"),
            ("Pedro Oliveira", "pedro@email.com", "pass", "manager"),
        ]
        users = []
        for name, email, raw_password, role in seed_users:
            user = User(name=name, email=email, role=role)
            user.set_password(raw_password)
            db.session.add(user)
            users.append(user)

        db.session.commit()

        seed_categories = [
            ("Backend", "Tarefas de backend", "#3498db"),
            ("Frontend", "Tarefas de frontend", "#2ecc71"),
            ("DevOps", "Tarefas de infraestrutura", "#e74c3c"),
            ("Bug", "Correção de bugs", "#e67e22"),
        ]
        categories = []
        for name, description, color in seed_categories:
            category = Category(name=name, description=description, color=color)
            db.session.add(category)
            categories.append(category)

        db.session.commit()

        now = utc_now()
        user_1, user_2, user_3 = users
        cat_backend, cat_frontend, cat_devops, cat_bug = categories

        tasks_data = [
            {
                "title": "Implementar autenticação JWT",
                "description": "Adicionar autenticação real com JWT",
                "status": "pending",
                "priority": 1,
                "user_id": user_1.id,
                "category_id": cat_backend.id,
                "due_date": now - timedelta(days=3),
            },
            {
                "title": "Criar tela de login",
                "description": "Tela de login responsiva",
                "status": "in_progress",
                "priority": 2,
                "user_id": user_2.id,
                "category_id": cat_frontend.id,
                "due_date": now + timedelta(days=5),
            },
            {
                "title": "Configurar CI/CD",
                "description": "Pipeline com GitHub Actions",
                "status": "done",
                "priority": 2,
                "user_id": user_3.id,
                "category_id": cat_devops.id,
                "tags": "devops,ci,github",
            },
            {
                "title": "Corrigir bug no filtro de busca",
                "description": "Filtro não funciona com caracteres especiais",
                "status": "pending",
                "priority": 1,
                "user_id": user_1.id,
                "category_id": cat_bug.id,
                "due_date": now - timedelta(days=1),
            },
            {
                "title": "Adicionar paginação na API",
                "description": "Endpoints retornam todos os registros",
                "status": "pending",
                "priority": 3,
                "user_id": user_1.id,
                "category_id": cat_backend.id,
                "due_date": now + timedelta(days=10),
            },
            {
                "title": "Escrever testes unitários",
                "description": "Cobertura mínima de 80%",
                "status": "pending",
                "priority": 2,
                "user_id": user_2.id,
                "category_id": cat_backend.id,
            },
            {
                "title": "Documentar API com Swagger",
                "description": "Gerar documentação automática",
                "status": "cancelled",
                "priority": 4,
                "user_id": user_3.id,
                "category_id": cat_backend.id,
            },
            {
                "title": "Refatorar models",
                "description": "Melhorar organização dos models",
                "status": "in_progress",
                "priority": 3,
                "user_id": user_2.id,
                "category_id": cat_backend.id,
                "tags": "refactor,tech-debt",
            },
            {
                "title": "Configurar monitoramento",
                "description": "Prometheus + Grafana",
                "status": "pending",
                "priority": 4,
                "user_id": user_3.id,
                "category_id": cat_devops.id,
                "due_date": now + timedelta(days=20),
            },
            {
                "title": "Melhorar validações de input",
                "description": "Usar marshmallow ou pydantic",
                "status": "pending",
                "priority": 3,
                "user_id": user_1.id,
                "category_id": cat_backend.id,
                "tags": "improvement,validation",
            },
        ]

        for task_entry in tasks_data:
            db.session.add(Task(**task_entry))

        db.session.commit()
        user_count = db.session.scalar(db.select(func.count(User.id)))
        category_count = db.session.scalar(db.select(func.count(Category.id)))
        task_count = db.session.scalar(db.select(func.count(Task.id)))
        print("Seed concluído com sucesso!")
        print(f"  {user_count} usuários")
        print(f"  {category_count} categorias")
        print(f"  {task_count} tasks")


if __name__ == "__main__":
    seed_data()
