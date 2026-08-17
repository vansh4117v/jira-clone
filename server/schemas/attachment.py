from datetime import datetime
from pydantic import BaseModel, ConfigDict


class PresignedUrlResponse(BaseModel):
    upload_url: str
    file_key: str


class AttachmentCreate(BaseModel):
    file_key: str
    file_name: str
    file_size: int
    file_type: str


class AttachmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    uploaded_by: int
    file_name: str
    file_url: str   # presigned GET URL injected at response time
    file_size: int
    file_type: str
    created_at: datetime
