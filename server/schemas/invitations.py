from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr


class InvitationBase(BaseModel):
    email: EmailStr

class InvitationCreate(InvitationBase):
    pass

class InvitationProject(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str

class InvitationInviter(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str

class InvitationResponse(InvitationBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    invited_by: int
    project_id: int
    token: str
    status: str
    created_at: datetime
    expires_at: datetime
    project: InvitationProject | None = None
    invited_by_user: InvitationInviter | None = None