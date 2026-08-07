from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from exceptions.exceptions import BadRequestError, NotFoundError
from models.task import Task, TaskStatus
from schemas.tasks import TaskCreate, TaskUpdate
from services.user import UserService


class TaskService:
    def __init__(self, db: Session, user_service: UserService = None):
        self.db = db
        self.user_service = user_service or UserService(db)

    def list_tasks_for_project(self, project_id: int, options: dict = None):
        if options is None:
            options = {}

        stmt = (
            select(Task)
            # .options(
            #     selectinload(Task.parent),
            #     selectinload(Task.children),
            #     selectinload(Task.labels),
            # )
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

        if options.get("include_subtasks"):
            pass
        elif "parent_id" in options and options["parent_id"] is not None:
            stmt = stmt.where(Task.parent_id == options["parent_id"])
        else:
            stmt = stmt.where(Task.parent_id.is_(None))

        return self.db.execute(stmt).scalars().all()

    def get_task_by_id(self, task_id: int) -> Task | None:
        stmt = (
            select(Task)
            .options(
                # selectinload(Task.parent),
                # selectinload(Task.children),
                # selectinload(Task.labels),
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
        return self.get_task_by_id(new_task.id)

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

        for key, value in update_data.items():
            setattr(task, key, value)

        self.db.commit()
        self.db.refresh(task)
        return self.get_task_by_id(task.id)

    def delete_task(self, task: Task) -> Task | None:
        if not task:
            return None
        self.db.delete(task)
        self.db.commit()
        return task