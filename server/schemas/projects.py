from datetime import datetime
from pydantic import BaseModel, ConfigDict

from schemas.user import UserResponse


class Project(BaseModel):
    name: str
    description: str | None = None


class ProjectCreate(Project):
    pass


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class ProjectResponse(Project):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_by: int
    created_at: datetime


class ProjectMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    user_id: int
    role: str
    joined_at: datetime
    user: UserResponse
