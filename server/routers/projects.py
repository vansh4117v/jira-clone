from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from server.dependencies.dependencies import CurrentUser, get_project_service
from server.schemas.projects import ProjectCreate, ProjectResponse
from server.services.projects import ProjectService


router = APIRouter()

@router.get("/projects",response_model=list[ProjectResponse])
async def get_projects(current_user: CurrentUser,project_service: Annotated[ProjectService, Depends(get_project_service)]):
    """
    Get all projects for the current user.
    """
    return project_service.get_projects_for_user(current_user.id)

@router.post("/projects", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate,
    current_user: CurrentUser,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    """
    Create a new project for the current user.
    """
    return project_service.create_project(
        name=project_data.name,
        description=project_data.description,
        owner_id=current_user.id,
    )

@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    current_user: CurrentUser,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    """
    Get a specific project by ID for the current user.
    """
    project = project_service.get_project_by_id(project_id,current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.patch("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_data: ProjectCreate,
    current_user: CurrentUser,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    """
    Update a specific project by ID for the current user.
    """
    updated_project = project_service.update_project(
        project_id=project_id,
        name=project_data.name,
        description=project_data.description,
        current_user_id=current_user.id
    )
    return updated_project