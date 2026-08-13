from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from models.notification import NotificationType


class NotificationResponse(BaseModel):
    id: int
    user_id: int
    task_id: int
    task_title: Optional[str] = None
    project_id: Optional[int] = None
    type: NotificationType
    message: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
