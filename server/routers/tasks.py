from typing import Annotated

from fastapi import APIRouter, Depends, status

from dependencies.dependencies import (
    CurrentUser,
    checkAccessForLabel,
    checkAccessForTask,
    get_comment_service,
    get_label_service,
    get_task_service,
)
from schemas.comment import CommentCreate, CommentResponse
from schemas.task_history import TaskHistoryResponse
from schemas.tasks import (
    TaskResponse,
    TaskResponseWithSubtasks,
    TaskSprintUpdate,
    TaskUpdate,
)
from services.comment import CommentService
from services.label import LabelService
from services.tasks import TaskService

router = APIRouter()


@router.get("/{task_id}", response_model=TaskResponseWithSubtasks, status_code=status.HTTP_200_OK)
def get_task(task: checkAccessForTask):
    (task.parent, task.children, task.labels)
    return task


@router.patch("/{task_id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
def update_task(
    task: checkAccessForTask,
    task_data: TaskUpdate,
    task_service: Annotated[TaskService, Depends(get_task_service)],
    current_user: CurrentUser,
):
    updated_task = task_service.update_task(task, task_data, current_user.id)
    return updated_task


@router.delete(
    "/{task_id}", response_model=TaskResponse, status_code=status.HTTP_200_OK
)
def delete_task(
    task: checkAccessForTask,
    task_service: Annotated[TaskService, Depends(get_task_service)],
):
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
    updated_task = label_service.remove_label_from_task(label=label, task=task)
    return updated_task


@router.get("/{task_id}/comments", response_model=list[CommentResponse], status_code=status.HTTP_200_OK)
def get_comments(
    task: checkAccessForTask,
    comment_service: Annotated[CommentService, Depends(get_comment_service)],
):
    return comment_service.get_comments(task_id=task.id)


@router.post("/{task_id}/comments", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
def create_comment(
    task: checkAccessForTask,
    comment_data: CommentCreate,
    comment_service: Annotated[CommentService, Depends(get_comment_service)],
    current_user: CurrentUser,
):
    return comment_service.create_comment(
        task_id=task.id, user_id=current_user.id, content=comment_data.content
    )


@router.delete("/{task_id}/comments/{comment_id}", response_model=CommentResponse, status_code=status.HTTP_200_OK)
def delete_comment(
    task: checkAccessForTask,
    comment_id: int,
    comment_service: Annotated[CommentService, Depends(get_comment_service)],
    current_user: CurrentUser,
):
    return comment_service.delete_comment(
        comment_id=comment_id, user_id=current_user.id, task_id=task.id
    )


@router.get("/{task_id}/history", response_model=list[TaskHistoryResponse], status_code=status.HTTP_200_OK)
def get_history(
    task: checkAccessForTask,
    task_service: Annotated[TaskService, Depends(get_task_service)],
):
    return task_service.get_task_history(task_id=task.id)


@router.patch("/{task_id}/sprint", response_model=TaskResponse, status_code=status.HTTP_200_OK)
def update_task_sprint(
    task: checkAccessForTask,
    sprint_payload: TaskSprintUpdate,
    task_service: Annotated[TaskService, Depends(get_task_service)],
    current_user: CurrentUser,
):
    return task_service.update_task_sprint(
        task=task,
        sprint_id=sprint_payload.sprint_id,
        actor_id=current_user.id,
    )
