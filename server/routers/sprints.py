from typing import Annotated

from fastapi import APIRouter, Depends, status

from dependencies.dependencies import (
    CurrentUser,
    checkAccessForSprint,
    checkOwnershipForSprint,
    get_sprint_service,
)
from schemas.sprint import SprintDetailResponse, SprintResponse, SprintUpdate
from services.sprint import SprintService

router = APIRouter()


@router.get(
    "/{sprint_id}",
    response_model=SprintDetailResponse,
    status_code=status.HTTP_200_OK,
)
def get_sprint(sprint: checkAccessForSprint):
    _ = sprint.tasks
    return sprint


@router.patch(
    "/{sprint_id}",
    response_model=SprintResponse,
    status_code=status.HTTP_200_OK,
)
def update_sprint(
    sprint: checkAccessForSprint,
    sprint_data: SprintUpdate,
    sprint_service: Annotated[SprintService, Depends(get_sprint_service)],
):
    return sprint_service.update_sprint(sprint, sprint_data)


@router.post(
    "/{sprint_id}/start",
    response_model=SprintResponse,
    status_code=status.HTTP_200_OK,
)
def start_sprint(
    sprint: checkAccessForSprint,
    sprint_service: Annotated[SprintService, Depends(get_sprint_service)],
):
    return sprint_service.start_sprint(sprint)


@router.post(
    "/{sprint_id}/complete",
    response_model=SprintResponse,
    status_code=status.HTTP_200_OK,
)
def complete_sprint(
    sprint: checkAccessForSprint,
    current_user: CurrentUser,
    sprint_service: Annotated[SprintService, Depends(get_sprint_service)],
):
    return sprint_service.complete_sprint(sprint, current_user.id)


@router.delete(
    "/{sprint_id}",
    response_model=SprintResponse,
    status_code=status.HTTP_200_OK,
)
def delete_sprint(
    sprint: checkOwnershipForSprint,
    sprint_service: Annotated[SprintService, Depends(get_sprint_service)],
):
    return sprint_service.delete_sprint(sprint)
