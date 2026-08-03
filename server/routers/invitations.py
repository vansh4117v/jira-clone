from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from dependencies.dependencies import (
    CurrentUser,
    get_invitation_service,
    get_project_service,
)
from schemas.invitations import InvitationCreate, InvitationResponse
from services.invitations import InvitationService
from services.projects import ProjectService

router = APIRouter()


@router.post("", response_model=InvitationResponse)
async def create_invitation(
    invitation_data: InvitationCreate,
    current_user: CurrentUser,
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    invitation_service: Annotated[InvitationService, Depends(get_invitation_service)],
):
    """
    Create a new invitation. Only project owner can send invitations.
    """
    project = project_service.get_project_by_id(invitation_data.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.created_by != current_user.id:
        raise HTTPException(
            status_code=403, detail="Only the project owner can send invitations"
        )

    result = await invitation_service.create_invitation(
        invitation_data, project, current_user.id
    )
    return result


@router.get("/{token}", response_model=InvitationResponse)
async def get_invitation_by_token(
    token: str,
    invitation_service: Annotated[InvitationService, Depends(get_invitation_service)],
):
    """
    Get an invitation by its token.
    """
    result = invitation_service.get_invitation_by_token(token)
    if not result:
        raise HTTPException(status_code=404, detail="Invitation not found")
    return result


@router.post("/{token}/accept", response_model=InvitationResponse)
async def accept_invitation(
    token: str,
    current_user: CurrentUser,
    invitation_service: Annotated[InvitationService, Depends(get_invitation_service)],
):
    """
    Accept an invitation using its token.
    """
    result = invitation_service.accept_invitation(token, current_user.id)
    return result