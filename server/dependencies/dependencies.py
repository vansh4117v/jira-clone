from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from config.config import oauth2_scheme
from config.db import get_db
from models.project import Project
from models.user import User
from services.auth import AuthService
from services.email import EmailService
from services.invitations import InvitationService
from services.projects import ProjectService
from services.token import TokenService
from services.user import UserService


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(db)


def get_auth_service(
    user_service: UserService = Depends(get_user_service),
) -> AuthService:
    return AuthService(user_service=user_service)


def get_project_service(db: Session = Depends(get_db)) -> ProjectService:
    return ProjectService(db)


def get_email_service() -> EmailService:
    return EmailService()


def get_invitation_service(
    db: Session = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
    project_service: ProjectService = Depends(get_project_service),
) -> InvitationService:
    return InvitationService(
        db=db, email_service=email_service, project_service=project_service
    )


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> User:
    email = TokenService.verify_access_token(token)
    user = user_service.get_user_by_email(email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user


def check_project_ownership(
    project_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> Project:
    project = project_service.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.created_by != current_user.id:
        raise HTTPException(
            status_code=403, detail="You do not have access to this project"
        )
    return project


def check_project_membership(
    project_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> Project:
    project = project_service.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    member_project = project_service.check_project_membership(
        project_id, current_user.id
    )
    if not member_project:
        raise HTTPException(
            status_code=403, detail="You do not have access to this project"
        )
    return member_project


CurrentUser = Annotated[User, Depends(get_current_user)]
checkProjectOwnership = Annotated[Project, Depends(check_project_ownership)]
checkProjectMembership = Annotated[Project, Depends(check_project_membership)]
