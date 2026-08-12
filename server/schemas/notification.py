from datetime import datetime
from pydantic import BaseModel, ConfigDict
from models.notification import NotificationType

class NotificationResponse(BaseModel):
    id: int
    user_id: int
    task_id: int
    type: NotificationType
    message: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
