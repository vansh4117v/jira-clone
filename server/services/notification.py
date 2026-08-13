from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload
from models.notification import Notification
from exceptions.exceptions import ForbiddenError, NotFoundError


class NotificationService:
    def __init__(self, db: Session):
        self.db = db

    def get_user_notifications(self, user_id: int) -> list[Notification]:
        stmt = (
            select(Notification)
            .options(joinedload(Notification.task))
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
        )
        notifications = self.db.execute(stmt).scalars().unique().all()
        for notif in notifications:
            if notif.task:
                notif.task_title = notif.task.title
                notif.project_id = notif.task.project_id
            else:
                notif.task_title = None
                notif.project_id = None
        return notifications

    def get_unread_count(self, user_id: int) -> int:
        stmt = (
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.is_read == False)
        )
        return self.db.execute(stmt).scalar() or 0

    def mark_as_read(self, notification_id: int, user_id: int) -> Notification:
        stmt = select(Notification).where(Notification.id == notification_id)
        notif = self.db.execute(stmt).scalar_one_or_none()
        if not notif:
            raise NotFoundError("Notification not found")
        if notif.user_id != user_id:
            raise ForbiddenError("You are not authorized to access this notification")

        notif.is_read = True
        self.db.commit()
        self.db.refresh(notif)
        return notif

    def mark_all_as_read(self, user_id: int) -> list[Notification]:
        stmt = select(Notification).where(Notification.user_id == user_id, Notification.is_read == False)
        notifs = self.db.execute(stmt).scalars().all()
        for notif in notifs:
            notif.is_read = True
        self.db.commit()
        return self.get_user_notifications(user_id)

