from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from config.db import get_db
from exceptions.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from models.attachment import Attachment
from models.label import Label
from models.project import Project
from models.sprint import Sprint
from models.task import Task
from models.user import User
from services.attachment import AttachmentService
from services.auth import AuthService
from services.comment import CommentService
from services.email import EmailService
from services.invitations import InvitationService
from services.label import LabelService
from services.notification import NotificationService
from services.projects import ProjectService
from services.sprint import SprintService
from services.tasks import TaskService
from services.token import TokenService
from services.user import UserService


def get_notification_service(db: Session = Depends(get_db)) -> NotificationService:
    return NotificationService(db)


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

def get_comment_service(db: Session = Depends(get_db)) -> CommentService:
    return CommentService(db)


def get_invitation_service(
    db: Session = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
    project_service: ProjectService = Depends(get_project_service),
) -> InvitationService:
    return InvitationService(
        db=db, email_service=email_service, project_service=project_service
    )


def get_current_user(
    request: Request,
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> User:
    token = request.cookies.get("access_token")
    if not token:
        raise UnauthorizedError("Not authenticated")
    email = TokenService.verify_access_token(token)
    user = user_service.get_user_by_email(email)
    if not user:
        raise UnauthorizedError("Invalid token")
    return user


def check_project_ownership(
    project_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> Project:
    project = project_service.get_project_by_id(project_id)
    if not project:
        raise NotFoundError("Project not found")
    if project.created_by != current_user.id:
        raise ForbiddenError("You do not have access to this project")
    return project


def check_project_membership(
    project_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> Project:
    project = project_service.get_project_by_id(project_id)
    if not project:
        raise NotFoundError("Project not found")
    member_project = project_service.check_project_membership(
        project_id, current_user.id
    )
    if not member_project:
        raise ForbiddenError("You do not have access to this project")
    return member_project


def get_task_service(
    db: Session = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> TaskService:
    return TaskService(db=db, user_service=user_service)


def check_access_for_task(
    task_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    task_service: Annotated[TaskService, Depends(get_task_service)],
) -> Task:
    task = task_service.get_task_by_id(task_id)
    if not task:
        raise NotFoundError("Task not found")
    project = project_service.get_project_by_id(task.project_id)
    if not project:
        raise NotFoundError("Project not found")
    member_project = project_service.check_project_membership(
        project.id, current_user.id
    )
    if not member_project:
        raise ForbiddenError("You do not have access to this task")
    return task


def get_label_service(
    db: Session = Depends(get_db),
) -> LabelService:
    return LabelService(db=db)


def get_sprint_service(
    db: Session = Depends(get_db),
) -> SprintService:
    return SprintService(db=db)


def check_access_for_label(
    label_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    label_service: Annotated[LabelService, Depends(get_label_service)],
) -> Label:
    label = label_service.get_label_by_id(label_id)
    if not label:
        raise NotFoundError("Label not found")
    project = project_service.get_project_by_id(label.project_id)
    if not project:
        raise NotFoundError("Project not found")
    member_project = project_service.check_project_membership(
        project.id, current_user.id
    )
    if not member_project:
        raise ForbiddenError("You do not have access to this label")
    return label


def check_access_for_sprint(
    sprint_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    sprint_service: Annotated[SprintService, Depends(get_sprint_service)],
) -> Sprint:
    sprint = sprint_service.get_sprint_by_id(sprint_id)
    if not sprint:
        raise NotFoundError("Sprint not found")
    project = project_service.get_project_by_id(sprint.project_id)
    if not project:
        raise NotFoundError("Project not found")
    member_project = project_service.check_project_membership(
        project.id, current_user.id
    )
    if not member_project:
        raise ForbiddenError("You do not have access to this sprint")
    return sprint


def check_ownership_for_sprint(
    sprint_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    sprint_service: Annotated[SprintService, Depends(get_sprint_service)],
) -> Sprint:
    sprint = sprint_service.get_sprint_by_id(sprint_id)
    if not sprint:
        raise NotFoundError("Sprint not found")
    project = project_service.get_project_by_id(sprint.project_id)
    if not project:
        raise NotFoundError("Project not found")
    if project.created_by != current_user.id:
        raise ForbiddenError("You do not have access to delete this sprint")
    return sprint


def get_attachment_service(db: Session = Depends(get_db)) -> AttachmentService:
    return AttachmentService(db)


def check_access_for_attachment_task(
    task_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    task_service: Annotated[TaskService, Depends(get_task_service)],
) -> Project:
    """Confirms the caller is a project member for the given task and returns
    the project (needed downstream for owner-check on delete)."""
    task = task_service.get_task_by_id(task_id)
    if not task:
        raise NotFoundError("Task not found")
    project = project_service.get_project_by_id(task.project_id)
    if not project:
        raise NotFoundError("Project not found")
    member = project_service.check_project_membership(project.id, current_user.id)
    if not member:
        raise ForbiddenError("You do not have access to this task")
    return project


CurrentUser = Annotated[User, Depends(get_current_user)]
checkProjectOwnership = Annotated[Project, Depends(check_project_ownership)]
checkProjectMembership = Annotated[Project, Depends(check_project_membership)]
checkAccessForTask = Annotated[Task, Depends(check_access_for_task)]
checkAccessForLabel = Annotated[Label, Depends(check_access_for_label)]
checkAccessForSprint = Annotated[Sprint, Depends(check_access_for_sprint)]
checkOwnershipForSprint = Annotated[Sprint, Depends(check_ownership_for_sprint)]
checkAccessForAttachmentTask = Annotated[Project, Depends(check_access_for_attachment_task)]

