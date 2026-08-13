from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from models.sprint import SprintStatus
from schemas.tasks import TaskResponse


class SprintCreate(BaseModel):
    name: str
    goal: Optional[str] = None
    start_date: date
    end_date: date


class SprintUpdate(BaseModel):
    name: Optional[str] = None
    goal: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class SprintResponse(BaseModel):
    id: int
    project_id: int
    name: str
    goal: Optional[str] = None
    start_date: date
    end_date: date
    status: SprintStatus
    task_count: int = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SprintDetailResponse(SprintResponse):
    tasks: list[TaskResponse] = []
