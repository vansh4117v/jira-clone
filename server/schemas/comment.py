from datetime import datetime
from pydantic import BaseModel, ConfigDict
from schemas.user import UserResponse


class CommentBase(BaseModel):
    content: str


class CommentCreate(CommentBase):
    pass


class CommentResponse(CommentBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    task_id: int
    user_id: int
    created_at: datetime
    user: UserResponse | None = None

