from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from schemas.user import UserResponse


class TaskHistoryResponse(BaseModel):
    id: int
    task_id: int
    user_id: int
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    changed_at: datetime
    user: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)