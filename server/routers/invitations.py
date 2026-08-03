from typing import Annotated

from fastapi import APIRouter, Depends, status

from dependencies.dependencies import (
    CurrentUser,
    get_invitation_service,
    get_project_service,
)
from exceptions.exceptions import ForbiddenError, NotFoundError
from schemas.invitations import InvitationCreate, InvitationResponse
from services.invitations import InvitationService
from services.projects import ProjectService

router = APIRouter()


@router.get(
    "/{token}", response_model=InvitationResponse, status_code=status.HTTP_200_OK
)
async def get_invitation_by_token(
    token: str,
    invitation_service: Annotated[InvitationService, Depends(get_invitation_service)],
):
    """
    Get an invitation by its token.
    """
    result = invitation_service.get_invitation_by_token(token)
    if not result:
        raise NotFoundError("Invitation not found")
    return result


@router.post(
    "/{token}/accept",
    response_model=InvitationResponse,
    status_code=status.HTTP_200_OK,
)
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
