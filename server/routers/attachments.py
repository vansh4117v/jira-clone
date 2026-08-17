from typing import Annotated
from fastapi import APIRouter, Depends, Query, status
from dependencies.dependencies import (
    CurrentUser,
    checkAccessForAttachmentTask,
    get_attachment_service,
    get_current_user,
    get_project_service,
)
from exceptions.exceptions import ForbiddenError, NotFoundError
from models.project import Project
from schemas.attachment import AttachmentCreate, AttachmentResponse, PresignedUrlResponse
from services.attachment import AttachmentService
from services.projects import ProjectService

tasks_router = APIRouter()

attachments_router = APIRouter()

@tasks_router.get(
    "/{task_id}/attachments/presigned-url",
    response_model=PresignedUrlResponse,
    status_code=status.HTTP_200_OK,
)
def get_presigned_upload_url(
    project: checkAccessForAttachmentTask,
    task_id: int,
    attachment_service: Annotated[AttachmentService, Depends(get_attachment_service)],
    filename: str = Query(..., description="Original file name"),
    filetype: str = Query(..., description="MIME type, e.g. image/png"),
):
    """Return a presigned S3 PUT URL (5-min expiry) for direct browser-to-S3 upload.
    The returned file_key must be passed to POST /tasks/{task_id}/attachments
    once the upload completes.
    """
    return attachment_service.generate_presigned_put(
        task_id=task_id,
        original_filename=filename,
        content_type=filetype,
    )


@tasks_router.post(
    "/{task_id}/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def confirm_attachment_upload(
    project: checkAccessForAttachmentTask,
    task_id: int,
    body: AttachmentCreate,
    current_user: CurrentUser,
    attachment_service: Annotated[AttachmentService, Depends(get_attachment_service)],
):
    """Create the DB row after the client confirms S3 upload succeeded.
    Never call this before the upload — the DB row only exists when the
    object is already in S3.
    """
    attachment = attachment_service.create_attachment(
        task_id=task_id,
        uploaded_by=current_user.id,
        file_key=body.file_key,
        file_name=body.file_name,
        file_size=body.file_size,
        file_type=body.file_type,
    )
    # Inject a fresh presigned GET URL so the response matches AttachmentResponse.
    return attachment_service._with_presigned_get(attachment)


@tasks_router.get(
    "/{task_id}/attachments",
    response_model=list[AttachmentResponse],
    status_code=status.HTTP_200_OK,
)
def list_attachments(
    project: checkAccessForAttachmentTask,
    task_id: int,
    attachment_service: Annotated[AttachmentService, Depends(get_attachment_service)],
):
    """List all attachments for a task.  Each item's file_url is a fresh
    presigned GET URL (10-min expiry); the raw S3 key is never exposed.
    """
    return attachment_service.list_attachments(task_id=task_id)


@attachments_router.delete(
    "/{attachment_id}",
    response_model=AttachmentResponse,
    status_code=status.HTTP_200_OK,
)
def delete_attachment(
    attachment_id: int,
    current_user: CurrentUser,
    attachment_service: Annotated[AttachmentService, Depends(get_attachment_service)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
):
    """Delete an attachment.  Allowed for: the uploader OR the project owner.

    S3 object is deleted first.  If S3 deletion fails the DB row is preserved
    (no orphaned records); the error is surfaced to the caller.
    """
    # We need the project to check ownership.  The service fetches the
    # attachment first, then looks up its task → project.
    return attachment_service.delete_attachment_by_id(
        attachment_id=attachment_id,
        requesting_user_id=current_user.id,
        project_service=project_service,
    )
