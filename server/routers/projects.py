from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from dependencies.dependencies import (
    CurrentUser,
    checkProjectMembership,
    checkProjectOwnership,
    get_project_service,
)
from models.project import Project
from schemas.projects import (
    ProjectCreate,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectUpdate,
)
from services.projects import ProjectService

router = APIRouter()


@router.get("", response_model=list[ProjectResponse])
async def get_projects(
    current_user: CurrentUser,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    """
    Get all projects for the current user (where user is owner or member).
    """
    return project_service.get_projects_for_user(current_user.id)


@router.post("", response_model=ProjectResponse)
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


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project: checkProjectMembership,
):
    """
    Get a specific project by ID for the current user.
    """
    return project


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project: checkProjectOwnership,
    project_data: ProjectUpdate,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    """
    Update a specific project by ID (owner only).
    """
    updated_project = project_service.update_project(
        project=project,
        name=project_data.name,
        description=project_data.description,
    )
    return updated_project


@router.delete("/{project_id}", response_model=ProjectResponse)
async def delete_project(
    project: checkProjectOwnership,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    """
    Delete a specific project by ID (owner only).
    """
    deleted_project = project_service.delete_project(project=project)
    return deleted_project


@router.get("/{project_id}/members", response_model=list[ProjectMemberResponse])
async def get_project_members(
    project: checkProjectMembership,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    """
    Get all members of a specific project.
    """
    return project_service.get_project_members(project_id=project.id)


@router.delete(
    "/{project_id}/members/{user_id}", response_model=ProjectMemberResponse
)
async def remove_project_member(
    project: checkProjectOwnership,
    user_id: int,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    """
    Remove a member from a specific project (owner only).
    """
    if project.created_by == user_id:
        raise HTTPException(
            status_code=400, detail="Cannot remove the project owner"
        )

    removed_member = project_service.remove_project_member(
        project_id=project.id, user_id=user_id
    )
    if not removed_member:
        raise HTTPException(
            status_code=404, detail="Member not found in the project"
        )
    return removed_member