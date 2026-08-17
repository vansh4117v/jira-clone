import re

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from exceptions.exceptions import BadRequestError, NotFoundError
from models.notification import Notification, NotificationType
from models.sprint import Sprint, SprintStatus
from models.task import Task, TaskStatus
from models.task_history import TaskHistory
from schemas.tasks import TaskCreate, TaskUpdate
from services.user import UserService


class TaskService:
    TRACKED_FIELDS = {"title", "description", "status", "priority", "due_date", "assignee_id", "parent_id"}

    def __init__(self, db: Session, user_service: UserService = None):
        self.db = db
        self.user_service = user_service or UserService(db)

    def list_tasks_for_project(self, project_id: int, options: dict = None):
        if options is None:
            options = {}

        stmt = (
            select(Task)
            .options(
                selectinload(Task.parent),
                selectinload(Task.children),
                selectinload(Task.labels),
            )
            .where(Task.project_id == project_id)
        )
        if options.get("status") is not None:
            stmt = stmt.where(Task.status == options["status"])
        if options.get("priority") is not None:
            stmt = stmt.where(Task.priority == options["priority"])
        if options.get("assignee_id") is not None:
            stmt = stmt.where(Task.assignee_id == options["assignee_id"])
        if options.get("due_date") is not None:
            stmt = stmt.where(Task.due_date == options["due_date"])
        if options.get("created_by") is not None:
            stmt = stmt.where(Task.created_by == options["created_by"])
        if options.get("sprint_id") is not None:
            stmt = stmt.where(Task.sprint_id == options["sprint_id"])

        if options.get("include_subtasks"):
            pass
        elif "parent_id" in options and options["parent_id"] is not None:
            stmt = stmt.where(Task.parent_id == options["parent_id"])
        else:
            stmt = stmt.where(Task.parent_id.is_(None))

        return self.db.execute(stmt).scalars().all()

    # Matches "TSK-42", "tsk-042", or a bare integer like "42".
    _KEY_RE = re.compile(r"^(?:tsk-)?(\d+)$", re.IGNORECASE)

    def search_tasks_in_project(self, project_id: int, query_str: str) -> list[Task]:
        if not query_str or not query_str.strip():
            return []

        q = query_str.strip()

        # ── Fast path: exact task-key lookup ──────────────────────────────────
        # The task key displayed in the UI is "TSK-{id}" but there is no
        # dedicated column; the numeric id *is* the key.  Handle both
        # "TSK-<n>" (case-insensitive) and bare integer strings.
        key_match = self._KEY_RE.match(q)
        if key_match:
            task_id = int(key_match.group(1))
            key_stmt = (
                select(Task)
                .options(
                    selectinload(Task.parent),
                    selectinload(Task.children),
                    selectinload(Task.labels),
                )
                .where(Task.project_id == project_id, Task.id == task_id)
            )
            task = self.db.execute(key_stmt).scalars().first()
            if task:
                return [task]
            # No task with that id in this project → fall through to ILIKE.

        # ── ILIKE fallback (title / description) ─────────────────────────────
        pattern = f"%{q}%"
        ilike_stmt = (
            select(Task)
            .options(
                selectinload(Task.parent),
                selectinload(Task.children),
                selectinload(Task.labels),
            )
            .where(
                Task.project_id == project_id,
                (Task.title.ilike(pattern) | Task.description.ilike(pattern)),
            )
        )
        return self.db.execute(ilike_stmt).scalars().all()

    def get_task_by_id(self, task_id: int) -> Task | None:
        stmt = (
            select(Task)
            .options(
                selectinload(Task.parent),
                selectinload(Task.children),
                selectinload(Task.labels),
            )
            .where(Task.id == task_id)
        )
        result = self.db.execute(stmt).scalars().first()
        return result

    def create_task(self, task_data: TaskCreate, current_user_id: int, project_id: int) -> Task:
        if task_data.parent_id:
            parent_task = self.get_task_by_id(task_data.parent_id)
            if not parent_task:
                raise NotFoundError(
                    f"Parent task with ID {task_data.parent_id} does not exist."
                )
            if parent_task.project_id != project_id:
                raise BadRequestError("Parent task must belong to the same project.")
            if parent_task.status == TaskStatus.done or parent_task.status == "done":
                raise BadRequestError("Cannot create a subtask for a completed task.")
            if parent_task.parent_id is not None:
                raise BadRequestError("Cannot create a subtask for a subtask.")

        if task_data.assignee_id:
            assignee = self.user_service.get_user_by_id(task_data.assignee_id)
            if not assignee:
                raise NotFoundError(
                    f"Assignee with ID {task_data.assignee_id} does not exist."
                )

        new_task = Task(**task_data.model_dump(), project_id=project_id)
        new_task.created_by = current_user_id
        self.db.add(new_task)
        self.db.commit()
        self.db.refresh(new_task)

        # Notify assignee if task was assigned to someone other than creator
        if new_task.assignee_id and new_task.assignee_id != current_user_id:
            notif = Notification(
                user_id=new_task.assignee_id,
                task_id=new_task.id,
                type=NotificationType.ASSIGNMENT,
                message=f"You were assigned to task '{new_task.title}'",
                is_read=False,
            )
            self.db.add(notif)
            self.db.commit()

        return self.get_task_by_id(new_task.id)

    def _record_history_and_notify(
        self,
        task: Task,
        changes: list[dict],
        actor_id: int,
        old_assignee_id: int | None = None,
    ):
        if not changes:
            return

        change_msgs = []
        for change in changes:
            field_name = change["field_name"]
            old_val_str = str(change["old_val"]) if change["old_val"] is not None else None
            new_val_str = str(change["new_val"]) if change["new_val"] is not None else None

            history_entry = TaskHistory(
                task_id=task.id,
                user_id=actor_id,
                field_name=field_name,
                old_value=old_val_str,
                new_value=new_val_str,
            )
            self.db.add(history_entry)

            field_display = field_name.replace("_", " ").title()
            change_msgs.append(f"{field_display} changed from '{old_val_str}' to '{new_val_str}'")

        recipients = set()
        if task.created_by:
            recipients.add(task.created_by)
        if task.assignee_id:
            recipients.add(task.assignee_id)
        if old_assignee_id:
            recipients.add(old_assignee_id)

        # Exclude person who made the change
        recipients.discard(actor_id)

        message = f"Task '{task.title}' updated: " + ", ".join(change_msgs)
        for recipient_id in recipients:
            notif = Notification(
                user_id=recipient_id,
                task_id=task.id,
                type=NotificationType.UPDATE,
                message=message,
                is_read=False,
            )
            self.db.add(notif)

    def update_task(
        self, task: Task, task_data: TaskUpdate, current_user_id: int
    ) -> Task | None:
        if not task:
            return None

        update_data = task_data.model_dump(exclude_unset=True)

        if "parent_id" in update_data:
            new_parent_id = update_data["parent_id"]
            if new_parent_id is not None:
                if new_parent_id == task.id:
                    raise BadRequestError("Task cannot be its own parent.")
                if len(task.children) > 0:
                    raise BadRequestError(
                        "Cannot turn a task that already has subtasks into a subtask."
                    )

                parent_task = self.get_task_by_id(new_parent_id)
                if not parent_task:
                    raise NotFoundError(
                        f"Parent task with ID {new_parent_id} does not exist."
                    )
                if parent_task.project_id != task.project_id:
                    raise BadRequestError("Parent task must belong to the same project.")
                if (
                    parent_task.status == TaskStatus.done
                    or parent_task.status == "done"
                ):
                    raise BadRequestError(
                        "Cannot assign a subtask to a completed task."
                    )
                if parent_task.parent_id is not None:
                    raise BadRequestError("Cannot create a subtask for a subtask.")

        if "assignee_id" in update_data and update_data["assignee_id"] is not None:
            assignee = self.user_service.get_user_by_id(update_data["assignee_id"])
            if not assignee:
                raise NotFoundError(
                    f"Assignee with ID {update_data['assignee_id']} does not exist."
                )

        old_assignee_id = task.assignee_id
        changes = []

        for key, value in update_data.items():
            old_val = getattr(task, key, None)
            if old_val != value:
                setattr(task, key, value)
                if key in self.TRACKED_FIELDS:
                    old_display = old_val.value if hasattr(old_val, "value") else old_val
                    new_display = value.value if hasattr(value, "value") else value

                    if key == "assignee_id":
                        old_u = self.user_service.get_user_by_id(int(old_val)) if old_val else None
                        new_u = self.user_service.get_user_by_id(int(value)) if value else None
                        old_display = old_u.name if old_u else "Unassigned"
                        new_display = new_u.name if new_u else "Unassigned"
                    elif key == "parent_id":
                        old_p = self.get_task_by_id(int(old_val)) if old_val else None
                        new_p = self.get_task_by_id(int(value)) if value else None
                        old_display = old_p.title if old_p else "None"
                        new_display = new_p.title if new_p else "None"

                    changes.append({
                        "field_name": key,
                        "old_val": old_display,
                        "new_val": new_display,
                    })

        self._record_history_and_notify(
            task=task,
            changes=changes,
            actor_id=current_user_id,
            old_assignee_id=old_assignee_id,
        )

        self.db.commit()
        self.db.refresh(task)
        return self.get_task_by_id(task.id)

    def get_task_history(self, task_id: int) -> list[TaskHistory]:
        stmt = (
            select(TaskHistory)
            .options(joinedload(TaskHistory.user))
            .where(TaskHistory.task_id == task_id)
            .order_by(TaskHistory.changed_at.desc(), TaskHistory.id.desc())
        )
        history_list = self.db.execute(stmt).scalars().all()

        return history_list

    def delete_task(self, task: Task) -> Task | None:
        if not task:
            return None
        self.db.delete(task)
        self.db.commit()
        return task

    def update_task_sprint(
        self, task: Task, sprint_id: int | None, actor_id: int
    ) -> Task:
        if task.sprint_id == sprint_id:
            return self.get_task_by_id(task.id)

        target_sprint = None
        if sprint_id is not None:
            target_sprint = self.db.execute(
                select(Sprint).where(Sprint.id == sprint_id)
            ).scalars().first()
            if not target_sprint:
                raise NotFoundError("Sprint not found")
            if target_sprint.project_id != task.project_id:
                raise BadRequestError(
                    "Target sprint does not belong to the same project"
                )
            if target_sprint.status == SprintStatus.completed:
                raise BadRequestError("Cannot assign tasks to a completed sprint")

        if task.sprint_id is not None:
            old_sprint = self.db.execute(
                select(Sprint).where(Sprint.id == task.sprint_id)
            ).scalars().first()
            old_val = old_sprint.name if old_sprint else f"Sprint #{task.sprint_id}"
        else:
            old_val = "Backlog"

        if target_sprint is not None:
            new_val = f"Moved to Sprint: {target_sprint.name}"
        else:
            new_val = "Moved to Backlog"

        history_entry = TaskHistory(
            task_id=task.id,
            user_id=actor_id,
            field_name="sprint",
            old_value=old_val,
            new_value=new_val,
        )
        self.db.add(history_entry)

        task.sprint_id = sprint_id
        self.db.commit()
        self.db.refresh(task)
        return self.get_task_by_id(task.id)