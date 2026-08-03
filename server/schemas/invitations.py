from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr


class InvitationBase(BaseModel):
    email: EmailStr
    project_id: int

class InvitationCreate(InvitationBase):
    pass

class InvitationResponse(InvitationBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    invited_by: int
    project_id: int
    email: EmailStr
    token: str
    status: str
    created_at: datetime
    expires_at: datetime