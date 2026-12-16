import logging
import smtplib
from dataclasses import dataclass
from typing import Callable

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SmtpConfig:
    host: str
    port: int
    user: str
    password: str

    @property
    def is_configured(self) -> bool:
        return bool(self.host and self.user and self.password)


class NotificationService:
    def __init__(
        self,
        smtp_config: SmtpConfig,
        smtp_factory: Callable[[str, int], smtplib.SMTP] = smtplib.SMTP,
    ):
        self._smtp_config = smtp_config
        self._smtp_factory = smtp_factory

    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        if not self._smtp_config.is_configured:
            logger.info("SMTP not configured; skipping email to recipient")
            return False

        try:
            with self._smtp_factory(
                self._smtp_config.host, self._smtp_config.port
            ) as server:
                server.starttls()
                server.login(self._smtp_config.user, self._smtp_config.password)
                message = f"Subject: {subject}\n\n{body}"
                server.sendmail(self._smtp_config.user, recipient, message)
            logger.info("Notification email sent successfully")
            return True
        except smtplib.SMTPException as exc:
            logger.error("Failed to send notification email: %s", exc)
            return False

    def notify_task_assigned(self, user, task) -> bool:
        subject = f"Nova task atribuída: {task.title}"
        body = (
            f"Olá {user.name},\n\n"
            f"A task '{task.title}' foi atribuída a você.\n\n"
            f"Prioridade: {task.priority}\nStatus: {task.status}"
        )
        return self.send_email(user.email, subject, body)

    def notify_task_overdue(self, user, task) -> bool:
        subject = f"Task atrasada: {task.title}"
        body = (
            f"Olá {user.name},\n\n"
            f"A task '{task.title}' está atrasada!\n\n"
            f"Data limite: {task.due_date}"
        )
        return self.send_email(user.email, subject, body)
