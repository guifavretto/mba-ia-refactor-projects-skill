from config import DEFAULT_PRIORITY, MAX_PRIORITY, MIN_PRIORITY, VALID_STATUSES
from database import db
from utils.helpers import format_date, utc_now


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default="pending")
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship("User", back_populates="tasks")
    category = db.relationship("Category", backref="tasks")

    def to_dict(
        self,
        include_overdue: bool = False,
        include_relations: bool = False,
    ) -> dict:
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "user_id": self.user_id,
            "category_id": self.category_id,
            "created_at": format_date(self.created_at),
            "updated_at": format_date(self.updated_at),
            "due_date": format_date(self.due_date),
            "tags": self.tags.split(",") if self.tags else [],
        }
        if include_overdue:
            data["overdue"] = self.is_overdue()
        if include_relations:
            data["user_name"] = self.user.name if self.user else None
            data["category_name"] = self.category.name if self.category else None
        return data

    @staticmethod
    def validate_status(new_status: str) -> bool:
        return new_status in VALID_STATUSES

    @staticmethod
    def validate_priority(priority: int) -> bool:
        return (
            not isinstance(priority, bool)
            and isinstance(priority, int)
            and MIN_PRIORITY <= priority <= MAX_PRIORITY
        )

    def is_overdue(self) -> bool:
        if self.due_date is None:
            return False
        return self.due_date < utc_now() and self.status not in ("done", "cancelled")
