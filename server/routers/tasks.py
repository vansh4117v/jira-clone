from typing import Annotated

from fastapi import APIRouter, Depends, status

from dependencies.dependencies import (
    CurrentUser,
    checkAccessForLabel,
    checkAccessForTask,
    get_label_service,
    get_task_service,
)
from schemas.tasks import TaskResponse, TaskResponseWithSubtasks, TaskUpdate
from services.label import LabelService
from services.tasks import TaskService

router = APIRouter()


@router.get("/{task_id}", response_model=TaskResponseWithSubtasks, status_code=status.HTTP_200_OK)
def get_task(task: checkAccessForTask):
    """
    Get a specific task by ID.
    """
    (task.parent,task.children,task.labels)  # Access the relationships to ensure they are loaded
    return task


@router.patch("/{task_id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
def update_task(
    task: checkAccessForTask,
    task_data: TaskUpdate,
    task_service: Annotated[TaskService, Depends(get_task_service)],
    current_user: CurrentUser,
):
    """
    Update a task by ID.
    """
    updated_task = task_service.update_task(task, task_data, current_user.id)
    return updated_task


@router.delete(
    "/{task_id}", response_model=TaskResponse, status_code=status.HTTP_200_OK
)
def delete_task(
    task: checkAccessForTask,
    task_service: Annotated[TaskService, Depends(get_task_service)],
):
    """
    Delete a task by ID.
    """
    deleted_task = task_service.delete_task(task)
    return deleted_task


@router.get(
    "/{task_id}/subtasks",
    response_model=list[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def get_subtasks(
    task: checkAccessForTask,
):
    """
    Get all subtasks for a parent task.
    """
    return task.children


@router.post(
    "/{task_id}/labels/{label_id}",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK,
)
def attach_labels_to_task(
    task: checkAccessForTask,
    label: checkAccessForLabel,
    label_service: Annotated[LabelService, Depends(get_label_service)],
):
    """
    Attach label to a task.
    """
    updated_task = label_service.add_label_to_task(label=label, task=task)
    return updated_task


@router.delete(
    "/{task_id}/labels/{label_id}",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK,
)
def detach_labels_from_task(
    task: checkAccessForTask,
    label: checkAccessForLabel,
    label_service: Annotated[LabelService, Depends(get_label_service)],
):
    """
    Detach label from a task.
    """
    updated_task = label_service.remove_label_from_task(label=label, task=task)
    return updated_task
