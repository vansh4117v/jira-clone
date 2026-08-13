from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from exceptions.exceptions import BadRequestError, NotFoundError
from models.notification import Notification, NotificationType
from models.sprint import Sprint, SprintStatus
from models.task import Task, TaskStatus
from models.task_history import TaskHistory
from schemas.sprint import SprintCreate, SprintUpdate


class SprintService:
    def __init__(self, db: Session):
        self.db = db

    def list_sprints_for_project(self, project_id: int) -> list[Sprint]:
        stmt = (
            select(Sprint)
            .options(selectinload(Sprint.tasks))
            .where(Sprint.project_id == project_id)
            .order_by(Sprint.created_at.asc(), Sprint.id.asc())
        )
        sprints = self.db.execute(stmt).scalars().all()
        for sprint in sprints:
            sprint.task_count = len(sprint.tasks)
        return sprints

    def get_sprint_by_id(self, sprint_id: int) -> Sprint | None:
        stmt = (
            select(Sprint)
            .options(selectinload(Sprint.tasks))
            .where(Sprint.id == sprint_id)
        )
        return self.db.execute(stmt).scalars().first()

    def create_sprint(self, project_id: int, sprint_data: SprintCreate) -> Sprint:
        if sprint_data.end_date < sprint_data.start_date:
            raise BadRequestError("Sprint end_date cannot be before start_date")

        new_sprint = Sprint(
            project_id=project_id,
            name=sprint_data.name,
            goal=sprint_data.goal,
            start_date=sprint_data.start_date,
            end_date=sprint_data.end_date,
            status=SprintStatus.planned,
        )
        self.db.add(new_sprint)
        self.db.commit()
        self.db.refresh(new_sprint)
        return self.get_sprint_by_id(new_sprint.id)

    def update_sprint(self, sprint: Sprint, sprint_data: SprintUpdate) -> Sprint:
        update_dict = sprint_data.model_dump(exclude_unset=True)
        # Exclude status update if somehow passed
        update_dict.pop("status", None)

        new_start = update_dict.get("start_date", sprint.start_date)
        new_end = update_dict.get("end_date", sprint.end_date)
        if new_end < new_start:
            raise BadRequestError("Sprint end_date cannot be before start_date")

        for field, value in update_dict.items():
            setattr(sprint, field, value)

        self.db.commit()
        self.db.refresh(sprint)
        return self.get_sprint_by_id(sprint.id)

    def start_sprint(self, sprint: Sprint) -> Sprint:
        if sprint.status == SprintStatus.completed:
            raise BadRequestError("Cannot start a completed sprint")

        active_stmt = select(Sprint).where(
            Sprint.project_id == sprint.project_id,
            Sprint.status == SprintStatus.active,
            Sprint.id != sprint.id,
        )
        existing_active = self.db.execute(active_stmt).scalars().first()
        if existing_active:
            raise BadRequestError(
                "Complete the current active sprint before starting a new one"
            )

        sprint.status = SprintStatus.active
        self.db.commit()
        self.db.refresh(sprint)
        return self.get_sprint_by_id(sprint.id)

    def complete_sprint(self, sprint: Sprint, actor_id: int) -> Sprint:
        if sprint.status != SprintStatus.active:
            raise BadRequestError("Only active sprints can be completed")

        sprint.status = SprintStatus.completed

        non_done_tasks = [
            task
            for task in sprint.tasks
            if task.status != TaskStatus.done and task.status != "done"
        ]

        sprint_name = sprint.name

        for task in non_done_tasks:
            task.sprint_id = None

            # Record TaskHistory
            history_entry = TaskHistory(
                task_id=task.id,
                user_id=actor_id,
                field_name="sprint",
                old_value=sprint_name,
                new_value="Backlog",
            )
            self.db.add(history_entry)

            # Notification for assignee
            if task.assignee_id is not None:
                notif = Notification(
                    user_id=task.assignee_id,
                    task_id=task.id,
                    type=NotificationType.UPDATE,
                    message=(
                        f"Task '{task.title}' was moved back to backlog "
                        f"because sprint '{sprint_name}' was completed."
                    ),
                    is_read=False,
                )
                self.db.add(notif)

        self.db.commit()
        self.db.refresh(sprint)
        return self.get_sprint_by_id(sprint.id)

    def delete_sprint(self, sprint: Sprint) -> Sprint:
        for task in sprint.tasks:
            task.sprint_id = None

        self.db.delete(sprint)
        self.db.commit()
        return sprint

    def get_backlog_tasks(self, project_id: int) -> list[Task]:
        stmt = (
            select(Task)
            .options(
                selectinload(Task.parent),
                selectinload(Task.children),
                selectinload(Task.labels),
            )
            .where(
                Task.project_id == project_id,
                Task.sprint_id.is_(None),
                Task.parent_id.is_(None),
            )
        )
        return self.db.execute(stmt).scalars().all()
