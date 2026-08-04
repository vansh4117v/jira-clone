from sqlalchemy import select
from sqlalchemy.orm import Session

from exceptions.exceptions import BadRequestError
from models.label import Label
from models.task import Task
from schemas.label import LabelCreate


class LabelService:
    def __init__(self, db: Session):
        self.db = db

    def get_label_by_id(self, label_id: int) -> Label | None:
        return self.db.execute(
            select(Label).where(Label.id == label_id)
        ).scalar_one_or_none()

    def create_label(self, project_id: int, data: LabelCreate) -> Label:
        existing = self.db.execute(
            select(Label).where(
                Label.project_id == project_id, Label.name == data.name
            )
        ).scalar_one_or_none()
        if existing:
            raise BadRequestError("Label with this name already exists in project")

        new_label = Label(project_id=project_id, name=data.name, color=data.color)
        self.db.add(new_label)
        self.db.commit()
        self.db.refresh(new_label)
        return new_label

    def get_labels_by_project(self, project_id: int) -> list[Label]:
        return (
            self.db.execute(select(Label).where(Label.project_id == project_id))
            .scalars()
            .all()
        )

    def delete_label(self, label: Label) -> Label:
        self.db.delete(label)
        self.db.commit()
        return label

    def add_label_to_task(self, label: Label, task: Task) -> Task:
        if label.project_id != task.project_id:
            raise BadRequestError("Label does not belong to the task's project")
        if label not in task.labels:
            task.labels.append(label)
            self.db.commit()
            self.db.refresh(task)
        return task

    def remove_label_from_task(self, label: Label, task: Task) -> Task:
        if label in task.labels:
            task.labels.remove(label)
            self.db.commit()
            self.db.refresh(task)
        return task
