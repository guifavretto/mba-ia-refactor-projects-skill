from datetime import timedelta
from flask import jsonify
from sqlalchemy import case, func
from config import HIGH_PRIORITY_MAX, RECENT_ACTIVITY_DAYS
from database import db
from middlewares import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import calculate_percentage, format_date, utc_now


class ReportController:
    @classmethod
    def summary_report(cls):
        now = utc_now()
        recent_cutoff = now - timedelta(days=RECENT_ACTIVITY_DAYS)

        task_agg = db.session.execute(
            db.select(
                func.count(Task.id).label("total_tasks"),
                func.sum(case((Task.status == "pending", 1), else_=0)).label("pending"),
                func.sum(case((Task.status == "in_progress", 1), else_=0)).label("in_progress"),
                func.sum(case((Task.status == "done", 1), else_=0)).label("done"),
                func.sum(case((Task.status == "cancelled", 1), else_=0)).label("cancelled"),
                func.sum(case((Task.priority == 1, 1), else_=0)).label("p1"),
                func.sum(case((Task.priority == 2, 1), else_=0)).label("p2"),
                func.sum(case((Task.priority == 3, 1), else_=0)).label("p3"),
                func.sum(case((Task.priority == 4, 1), else_=0)).label("p4"),
                func.sum(case((Task.priority == 5, 1), else_=0)).label("p5"),
                func.sum(case((Task.created_at >= recent_cutoff, 1), else_=0)).label(
                    "recent_tasks"
                ),
                func.sum(
                    case(
                        (
                            (Task.status == "done") & (Task.updated_at >= recent_cutoff),
                            1,
                        ),
                        else_=0,
                    )
                ).label("recent_done"),
            )
        ).one()

        total_users = int(db.session.scalar(db.select(func.count(User.id))) or 0)
        total_categories = int(
            db.session.scalar(db.select(func.count(Category.id))) or 0
        )

        overdue_tasks = db.session.scalars(
            db.select(Task)
            .where(
                Task.due_date.is_not(None),
                Task.due_date < now,
                Task.status.notin_(("done", "cancelled")),
            )
            .order_by(Task.due_date)
        ).all()

        overdue_list = [
            {
                "id": task.id,
                "title": task.title,
                "due_date": format_date(task.due_date),
                "days_overdue": (now - task.due_date).days,
            }
            for task in overdue_tasks
        ]

        user_rows = db.session.execute(
            db.select(
                User.id.label("user_id"),
                User.name.label("user_name"),
                func.count(Task.id).label("total_tasks"),
                func.sum(case((Task.status == "done", 1), else_=0)).label(
                    "completed_tasks"
                ),
            )
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id, User.name)
            .order_by(User.id)
        ).all()

        user_stats = []
        for row in user_rows:
            total = int(row.total_tasks or 0)
            completed = int(row.completed_tasks or 0)
            user_stats.append(
                {
                    "user_id": row.user_id,
                    "user_name": row.user_name,
                    "total_tasks": total,
                    "completed_tasks": completed,
                    "completion_rate": calculate_percentage(completed, total),
                }
            )

        report = {
            "generated_at": format_date(now),
            "overview": {
                "total_tasks": int(task_agg.total_tasks or 0),
                "total_users": total_users,
                "total_categories": total_categories,
            },
            "tasks_by_status": {
                "pending": int(task_agg.pending or 0),
                "in_progress": int(task_agg.in_progress or 0),
                "done": int(task_agg.done or 0),
                "cancelled": int(task_agg.cancelled or 0),
            },
            "tasks_by_priority": {
                "critical": int(task_agg.p1 or 0),
                "high": int(task_agg.p2 or 0),
                "medium": int(task_agg.p3 or 0),
                "low": int(task_agg.p4 or 0),
                "minimal": int(task_agg.p5 or 0),
            },
            "overdue": {
                "count": len(overdue_list),
                "tasks": overdue_list,
            },
            "recent_activity": {
                "tasks_created_last_7_days": int(task_agg.recent_tasks or 0),
                "tasks_completed_last_7_days": int(task_agg.recent_done or 0),
            },
            "user_productivity": user_stats,
        }
        return jsonify(report), 200

    @classmethod
    def user_report(cls, user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            raise NotFoundError("Usuário não encontrado")

        now = utc_now()
        agg = db.session.execute(
            db.select(
                func.count(Task.id).label("total"),
                func.sum(case((Task.status == "done", 1), else_=0)).label("done"),
                func.sum(case((Task.status == "pending", 1), else_=0)).label("pending"),
                func.sum(case((Task.status == "in_progress", 1), else_=0)).label(
                    "in_progress"
                ),
                func.sum(case((Task.status == "cancelled", 1), else_=0)).label(
                    "cancelled"
                ),
                func.sum(
                    case((Task.priority <= HIGH_PRIORITY_MAX, 1), else_=0)
                ).label("high_priority"),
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
            ).where(Task.user_id == user_id)
        ).one()

        total = int(agg.total or 0)
        done = int(agg.done or 0)

        return (
            jsonify(
                {
                    "user": {
                        "id": user.id,
                        "name": user.name,
                        "email": user.email,
                    },
                    "statistics": {
                        "total_tasks": total,
                        "done": done,
                        "pending": int(agg.pending or 0),
                        "in_progress": int(agg.in_progress or 0),
                        "cancelled": int(agg.cancelled or 0),
                        "overdue": int(agg.overdue or 0),
                        "high_priority": int(agg.high_priority or 0),
                        "completion_rate": calculate_percentage(done, total),
                    },
                }
            ),
            200,
        )
