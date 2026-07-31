from pydantic import BaseModel, ConfigDict


class Project(BaseModel):
    name: str
    description: str | None

class ProjectCreate(Project):
    pass

class ProjectUpdate(BaseModel):
    name: str | None
    description: str | None

class ProjectResponse(Project):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_by: int
    created_at: str
