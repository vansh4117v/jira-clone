from sqlalchemy.orm import Session, joinedload
from models.comment import Comment
from models.notification import Notification, NotificationType
from models.task import Task
from sqlalchemy import select
from exceptions.exceptions import ForbiddenError, NotFoundError

class CommentService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_comment(self, task_id: int, user_id: int, content: str) -> Comment:
        comment = Comment(task_id=task_id, user_id=user_id, content=content)
        self.db.add(comment)
        self.db.commit()
        self.db.refresh(comment)

        task = self.db.execute(select(Task).where(Task.id == task_id)).scalar_one_or_none()
        if task:
            recipients = set()
            if task.created_by:
                recipients.add(task.created_by)
            if task.assignee_id:
                recipients.add(task.assignee_id)
            recipients.discard(user_id)

            for recipient_id in recipients:
                notif = Notification(
                    user_id=recipient_id,
                    task_id=task.id,
                    type=NotificationType.COMMENT,
                    message=f"New comment added on task '{task.title}'",
                    is_read=False,
                )
                self.db.add(notif)
            if recipients:
                self.db.commit()

        # Fetch with user loaded
        return self.db.execute(
            select(Comment).options(joinedload(Comment.user)).where(Comment.id == comment.id)
        ).scalar_one()
    
    def get_comments(self, task_id: int) -> list[Comment]:
        comments = self.db.execute(
            select(Comment).options(joinedload(Comment.user)).where(Comment.task_id == task_id).order_by(Comment.created_at.asc())
        ).scalars().all()
        return comments

    def delete_comment(self, comment_id: int, user_id: int, task_id: int | None = None) -> Comment:
        comment = self.db.execute(select(Comment).where(Comment.id == comment_id)).scalar_one_or_none()
        if not comment:
            raise NotFoundError("Comment not found")
        if task_id is not None and comment.task_id != task_id:
            raise NotFoundError("Comment not found for this task")
        if comment.user_id != user_id:
            raise ForbiddenError("You are not authorized to delete this comment")
        self.db.delete(comment)
        self.db.commit()
        return comment