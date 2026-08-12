from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

from models.task import TaskPriority, TaskStatus
from schemas.label import LabelResponse


class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: Optional[TaskStatus] = TaskStatus.todo
    priority: Optional[TaskPriority] = TaskPriority.medium
    due_date: Optional[datetime] = None
    assignee_id: Optional[int] = None


class TaskCreate(TaskBase):
    parent_id: Optional[int] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    assignee_id: Optional[int] = None
    parent_id: Optional[int] = None


class TaskSprintUpdate(BaseModel):
    sprint_id: Optional[int] = None


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    sprint_id: Optional[int] = None
    created_by: int
    parent_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    labels: list[LabelResponse] = Field(default_factory=list)


class TaskResponseWithSubtasks(TaskResponse):
    children: Optional[list["TaskResponse"]] = Field(default_factory=list)

