from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from config.settings import settings
from exceptions.exceptions import BadRequestError, NotFoundError
from models.invitation import Invitation, InvitationStatus
from models.project import Project
from models.user import User
from schemas.invitations import InvitationCreate
from services.email import EmailService
from services.projects import ProjectService


class InvitationService:
    def __init__(
        self,
        db: Session,
        email_service: EmailService,
        project_service: ProjectService,
    ):
        self.db = db
        self.email_service = email_service
        self.project_service = project_service

    def get_invitation_by_email(self, email: str, project_id: int):
        return self.db.execute(
            select(Invitation).where(
                Invitation.email == email, Invitation.project_id == project_id
            )
        ).scalars().first()

    async def create_invitation(
        self, invitation_data: InvitationCreate, project: Project, current_user: User
    ) -> Invitation:
        existing = self.get_invitation_by_email(invitation_data.email, project.id)
        if existing and existing.status == InvitationStatus.pending:
            expires_at = existing.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at > datetime.now(timezone.utc):
                raise BadRequestError(
                    "An active invitation has already been sent to this email for this project"
                )

        if current_user.email == invitation_data.email:
            raise BadRequestError("Cannot invite yourself")

        token = uuid.uuid4().hex
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        await self.email_service.send_invitation_email(
            email=invitation_data.email,
            project_name=project.name,
            invitation_link=f"{settings.frontend_url}/invite/{token}",
        )

        new_invitation = Invitation(
            email=invitation_data.email,
            project_id=project.id,
            invited_by=current_user.id,
            token=token,
            status=InvitationStatus.pending,
            expires_at=expires_at,
        )
        self.db.add(new_invitation)
        self.db.commit()
        self.db.refresh(new_invitation)
        return new_invitation

    def get_invitation_by_token(self, token: str) -> Invitation | None:
        return self.db.execute(
            select(Invitation)
            .options(joinedload(Invitation.project), joinedload(Invitation.invited_by_user))
            .where(Invitation.token == token)
        ).scalar_one_or_none()

    def accept_invitation(self, token: str, user_id: int) -> Invitation:
        invitation = self.get_invitation_by_token(token)
        if not invitation:
            raise NotFoundError("Invitation not found")
        if invitation.status == InvitationStatus.accepted:
            raise BadRequestError("Invitation has already been accepted")
        if invitation.status == InvitationStatus.expired:
            raise BadRequestError("Invitation has expired")

        current_time = datetime.now(timezone.utc)
        expires_at = invitation.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at < current_time:
            invitation.status = InvitationStatus.expired
            self.db.commit()
            self.db.refresh(invitation)
            raise BadRequestError("Invitation has expired")

        # Check if user with user_id exists
        user = self.db.execute(
            select(User).where(User.id == user_id)
        ).scalar_one_or_none()
        if not user:
            raise NotFoundError("User not found")
        if user.email != invitation.email:
            raise BadRequestError(
                "This invitation was sent to a different email address"
            )

        invitation.status = InvitationStatus.accepted
        self.project_service.add_project_member(
            invitation.project_id, user_id, role="member"
        )
        self.db.commit()
        self.db.refresh(invitation)
        return invitation