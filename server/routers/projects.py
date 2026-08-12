from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from dependencies.dependencies import (
    CurrentUser,
    checkProjectMembership,
    checkProjectOwnership,
    get_invitation_service,
    get_label_service,
    get_project_service,
    get_sprint_service,
    get_task_service,
)
from exceptions.exceptions import BadRequestError, ForbiddenError, NotFoundError
from models.project import Project
from models.task import TaskPriority, TaskStatus
from schemas.invitations import InvitationCreate, InvitationResponse
from schemas.label import LabelCreate, LabelResponse
from schemas.projects import (
    ProjectCreate,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectUpdate,
)
from schemas.sprint import SprintCreate, SprintResponse
from schemas.tasks import TaskCreate, TaskResponse
from services.invitations import InvitationService
from services.label import LabelService
from services.projects import ProjectService
from services.sprint import SprintService
from services.tasks import TaskService

router = APIRouter()


@router.get("", response_model=list[ProjectResponse], status_code=status.HTTP_200_OK)
async def get_projects(
    current_user: CurrentUser,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    return project_service.get_projects_for_user(current_user.id)


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    current_user: CurrentUser,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    return project_service.create_project(
        name=project_data.name,
        description=project_data.description,
        owner_id=current_user.id,
    )


@router.get(
    "/{project_id}", response_model=ProjectResponse, status_code=status.HTTP_200_OK
)
async def get_project(
    project: checkProjectMembership,
):
    return project


@router.patch(
    "/{project_id}", response_model=ProjectResponse, status_code=status.HTTP_200_OK
)
async def update_project(
    project: checkProjectOwnership,
    project_data: ProjectUpdate,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    updated_project = project_service.update_project(
        project=project,
        name=project_data.name,
        description=project_data.description,
    )
    return updated_project


@router.delete(
    "/{project_id}", response_model=ProjectResponse, status_code=status.HTTP_200_OK
)
async def delete_project(
    project: checkProjectOwnership,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    deleted_project = project_service.delete_project(project=project)
    return deleted_project


@router.get(
    "/{project_id}/members",
    response_model=list[ProjectMemberResponse],
    status_code=status.HTTP_200_OK,
)
async def get_project_members(
    project: checkProjectMembership,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    return project_service.get_project_members(project_id=project.id)


@router.delete(
    "/{project_id}/members/{user_id}",
    response_model=ProjectMemberResponse,
    status_code=status.HTTP_200_OK,
)
async def remove_project_member(
    project: checkProjectOwnership,
    user_id: int,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    if project.created_by == user_id:
        raise BadRequestError("Cannot remove the project owner")

    removed_member = project_service.remove_project_member(
        project_id=project.id, user_id=user_id
    )
    if not removed_member:
        raise NotFoundError("Member not found in the project")
    return removed_member


@router.post(
    "/{project_id}/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_invitation(
    invitation_data: InvitationCreate,
    current_user: CurrentUser,
    project: checkProjectOwnership,
    invitation_service: Annotated[InvitationService, Depends(get_invitation_service)],
):
    result = await invitation_service.create_invitation(
        invitation_data, project, current_user
    )
    return result


@router.get(
    "/{project_id}/tasks",
    response_model=list[TaskResponse],
    status_code=status.HTTP_200_OK,
)
async def get_project_tasks(
    project: checkProjectMembership,
    task_service: Annotated[TaskService, Depends(get_task_service)],
    status: TaskStatus | None = Query(None),
    priority: TaskPriority | None = Query(None),
    assignee_id: int | None = Query(None),
    due_date: datetime | None = Query(None),
    created_by: int | None = Query(None),
    parent_id: int | None = Query(None),
    include_subtasks: bool = Query(False),
    sprint_id: int | None = Query(None),
):
    options = {
        "status": status,
        "priority": priority,
        "assignee_id": assignee_id,
        "due_date": due_date,
        "created_by": created_by,
        "parent_id": parent_id,
        "include_subtasks": include_subtasks,
        "sprint_id": sprint_id,
    }
    return task_service.list_tasks_for_project(project.id, options)


@router.post(
    "/{project_id}/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_task_for_project(
    project: checkProjectMembership,
    task_data: TaskCreate,
    task_service: Annotated[TaskService, Depends(get_task_service)],
    current_user: CurrentUser,
):
    new_task = task_service.create_task(task_data, current_user.id, project.id)
    return new_task


@router.get(
    "/{project_id}/labels",
    response_model=list[LabelResponse],
    status_code=status.HTTP_200_OK,
)
def get_project_labels(
    project: checkProjectMembership,
    label_service: Annotated[LabelService, Depends(get_label_service)],
):
    return label_service.get_labels_by_project(project.id)


@router.post(
    "/{project_id}/labels",
    response_model=LabelResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_label_for_project(
    project: checkProjectMembership,
    label_data: LabelCreate,
    label_service: Annotated[LabelService, Depends(get_label_service)],
):
    new_label = label_service.create_label(project.id, label_data)
    return new_label


@router.get(
    "/{project_id}/search",
    response_model=list[TaskResponse],
    status_code=status.HTTP_200_OK,
)
async def search_project(
    project: checkProjectMembership,
    task_service: Annotated[TaskService, Depends(get_task_service)],
    q: str = Query("", description="Search query string"),
):
    return task_service.search_tasks_in_project(project_id=project.id, query_str=q)


@router.get(
    "/{project_id}/sprints",
    response_model=list[SprintResponse],
    status_code=status.HTTP_200_OK,
)
def get_project_sprints(
    project: checkProjectMembership,
    sprint_service: Annotated[SprintService, Depends(get_sprint_service)],
):
    return sprint_service.list_sprints_for_project(project.id)


@router.post(
    "/{project_id}/sprints",
    response_model=SprintResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_sprint_for_project(
    project: checkProjectMembership,
    sprint_data: SprintCreate,
    sprint_service: Annotated[SprintService, Depends(get_sprint_service)],
):
    return sprint_service.create_sprint(project.id, sprint_data)


@router.get(
    "/{project_id}/backlog",
    response_model=list[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def get_project_backlog(
    project: checkProjectMembership,
    sprint_service: Annotated[SprintService, Depends(get_sprint_service)],
):
    return sprint_service.get_backlog_tasks(project.id)
