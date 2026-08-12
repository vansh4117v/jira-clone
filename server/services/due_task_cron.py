import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from models.notification import Notification, NotificationType
from models.task import Task, TaskStatus
from services.email import EmailService

logger = logging.getLogger(__name__)


class DueTaskCronService:
    def __init__(self, db: Session, email_service: EmailService = None):
        self.db = db
        self.email_service = email_service or EmailService()

    async def run_due_tasks_check(self) -> int:
        """
        Queries tasks due within 24 hours that are not done,
        creates a Notification entry for each assigned user,
        and sends a reminder email.
        """
        now = datetime.now(timezone.utc)
        due_threshold = now + timedelta(hours=24)

        stmt = (
            select(Task)
            .options(joinedload(Task.assignee))
            .where(
                Task.status != TaskStatus.done,
                Task.status != "done",
                Task.due_date.isnot(None),
                Task.due_date >= now,
                Task.due_date <= due_threshold,
                Task.assignee_id.isnot(None),
            )
        )
        tasks = self.db.execute(stmt).scalars().all()
        logger.info(f"[Cron Job] Found {len(tasks)} tasks due within 24 hours.")

        processed_count = 0
        for task in tasks:
            if not task.assignee:
                continue

            due_str = task.due_date.strftime("%Y-%m-%d %H:%M:%S UTC")

            # Check if notification was already sent to avoid duplicate spam
            existing_notif = self.db.execute(
                select(Notification).where(
                    Notification.user_id == task.assignee_id,
                    Notification.task_id == task.id,
                    Notification.type == NotificationType.DUE_REMINDER,
                )
            ).scalar_one_or_none()

            if not existing_notif:
                notif = Notification(
                    user_id=task.assignee_id,
                    task_id=task.id,
                    type=NotificationType.DUE_REMINDER,
                    message=f"Task '{task.title}' is due within 24 hours (due at {due_str}).",
                    is_read=False,
                )
                self.db.add(notif)
                self.db.commit()

                # Send Email Notification
                try:
                    await self.email_service.send_due_task_email(
                        email=task.assignee.email,
                        user_name=task.assignee.name,
                        task_title=task.title,
                        due_date=due_str,
                    )
                    processed_count += 1
                except Exception as e:
                    logger.error(f"Failed to send email to {task.assignee.email}: {e}")

        return processed_count
