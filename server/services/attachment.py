"""
AttachmentService — all S3 and DB logic for file attachments.

Design notes:
- The Attachment.file_url column stores the S3 *object key*, not a public URL.
  A presigned GET URL is generated fresh on every list request (10-minute expiry).
- Uploads: the client receives a presigned PUT URL (5-minute expiry) for direct
  browser-to-S3 upload.  The DB row is only created after the client confirms
  the upload succeeded by calling POST /tasks/{id}/attachments.
- Deletes: S3 object is deleted first; if that fails the DB row is NOT removed so
  we never end up with orphaned DB records pointing to missing S3 objects.
"""

import re
import uuid

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from sqlalchemy import select
from sqlalchemy.orm import Session

from config.settings import settings
from exceptions.exceptions import ForbiddenError, InternalServerError, NotFoundError
from models.attachment import Attachment
from models.task import Task


_UNSAFE_RE = re.compile(r"[^\w.\-]")  # keep word chars, dots, hyphens


def _sanitize_filename(name: str) -> str:
    """Strip path separators and characters that are unsafe in S3 keys."""
    base = name.split("/")[-1].split("\\")[-1]          # strip any path prefix
    return _UNSAFE_RE.sub("_", base) or "file"


from botocore.config import Config

def _make_s3_client():
    return boto3.client(
        "s3",
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        config=Config(signature_version="s3v4"),
        endpoint_url=f"https://s3.{settings.aws_region}.amazonaws.com"
    )


class AttachmentService:
    PRESIGNED_PUT_EXPIRY = 300    # 5 minutes
    PRESIGNED_GET_EXPIRY = 600    # 10 minutes

    def __init__(self, db: Session):
        self.db = db
        self._s3 = _make_s3_client()
        self._bucket = settings.s3_bucket_name

    def generate_presigned_put(
        self, task_id: int, original_filename: str, content_type: str
    ) -> dict:
        """Return { upload_url, file_key } for a direct browser-to-S3 PUT."""
        safe_name = _sanitize_filename(original_filename)
        file_key = f"tasks/{task_id}/{uuid.uuid4()}-{safe_name}"

        try:
            upload_url = self._s3.generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": self._bucket,
                    "Key": file_key,
                    "ContentType": content_type,
                },
                ExpiresIn=self.PRESIGNED_PUT_EXPIRY,
            )
        except (BotoCoreError, ClientError) as exc:
            raise InternalServerError(f"Could not generate upload URL: {exc}") from exc

        return {"upload_url": upload_url, "file_key": file_key}

    def create_attachment(
        self,
        task_id: int,
        uploaded_by: int,
        file_key: str,
        file_name: str,
        file_size: int,
        file_type: str,
    ) -> Attachment:
        """Persist the attachment record.  file_key is stored in file_url."""
        attachment = Attachment(
            task_id=task_id,
            uploaded_by=uploaded_by,
            file_url=file_key,   # store the S3 key, not a public URL
            file_name=file_name,
            file_size=file_size,
            file_type=file_type,
        )
        self.db.add(attachment)
        self.db.commit()
        self.db.refresh(attachment)
        return attachment

    def list_attachments(self, task_id: int) -> list[dict]:
        """Return attachments with a freshly generated presigned GET URL each."""
        rows = (
            self.db.execute(
                select(Attachment)
                .where(Attachment.task_id == task_id)
                .order_by(Attachment.created_at.asc())
            )
            .scalars()
            .all()
        )
        return [self._with_presigned_get(a) for a in rows]

    def _with_presigned_get(self, attachment: Attachment) -> dict:
        """Build a dict matching AttachmentResponse, injecting a live presigned URL."""
        try:
            download_url = self._s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._bucket, "Key": attachment.file_url},
                ExpiresIn=self.PRESIGNED_GET_EXPIRY,
            )
        except (BotoCoreError, ClientError) as exc:
            raise InternalServerError(
                f"Could not generate download URL for attachment {attachment.id}: {exc}"
            ) from exc

        return {
            "id": attachment.id,
            "task_id": attachment.task_id,
            "uploaded_by": attachment.uploaded_by,
            "file_name": attachment.file_name,
            "file_url": download_url,   # presigned GET, not the stored key
            "file_size": attachment.file_size,
            "file_type": attachment.file_type,
            "created_at": attachment.created_at,
        }

    def delete_attachment_by_id(
        self,
        attachment_id: int,
        requesting_user_id: int,
        project_service,          # ProjectService — avoid circular import with type hint
    ) -> dict:
        """
        Delete permission: uploader OR project owner.

        Resolves the project via project_service so the caller (router) doesn't
        need to know the task_id or project_id up front.

        S3 object is removed first.  If that fails, the DB row is preserved so
        we never end up with orphaned DB records pointing to missing S3 objects.
        """
        attachment = self.db.execute(
            select(Attachment).where(Attachment.id == attachment_id)
        ).scalar_one_or_none()

        if not attachment:
            raise NotFoundError("Attachment not found")

        task = self.db.execute(
            select(Task).where(Task.id == attachment.task_id)
        ).scalar_one_or_none()

        if not task:
            raise NotFoundError("Task not found")

        project = project_service.get_project_by_id(task.project_id)
        if not project:
            raise NotFoundError("Project not found")

        # Membership check
        member = project_service.check_project_membership(project.id, requesting_user_id)
        if not member:
            raise ForbiddenError("You do not have access to this project")

        is_uploader = attachment.uploaded_by == requesting_user_id
        is_owner = project.created_by == requesting_user_id
        if not (is_uploader or is_owner):
            raise ForbiddenError("You are not authorised to delete this attachment")

        # Delete from S3 first — if this raises, the DB row survives.
        try:
            self._s3.delete_object(Bucket=self._bucket, Key=attachment.file_url)
        except (BotoCoreError, ClientError) as exc:
            raise InternalServerError(
                f"S3 deletion failed; DB record preserved: {exc}"
            ) from exc

        # S3 delete succeeded — now remove the DB row.
        snapshot = self._with_presigned_get_safe(attachment)
        self.db.delete(attachment)
        self.db.commit()
        return snapshot


    def _with_presigned_get_safe(self, attachment: Attachment) -> dict:
        """Like _with_presigned_get but returns a plain-URL fallback on error
        (used only for the delete response where the object is already gone)."""
        try:
            return self._with_presigned_get(attachment)
        except InternalServerError:
            # Object already gone; return a placeholder so the response still works.
            return {
                "id": attachment.id,
                "task_id": attachment.task_id,
                "uploaded_by": attachment.uploaded_by,
                "file_name": attachment.file_name,
                "file_url": "",
                "file_size": attachment.file_size,
                "file_type": attachment.file_type,
                "created_at": attachment.created_at,
            }
