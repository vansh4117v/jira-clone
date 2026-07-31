from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from models.project import Project
from server.models.project_member import ProjectMember


class ProjectService:
    def __init__(self, db: Session):
        self.db = db

    def get_projects_for_user(self, user_id: int) -> list[Project]:
        return (
            self.db.execute(select(Project).where(Project.created_by == user_id))
            .scalars()
            .all()
        )

    def get_project_by_id(self, project_id: int, user_id: int) -> Project | None:
        result = self.db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
            ).options(joinedload(ProjectMember.project))
        ).scalar_one_or_none()
        if not result:
            return None
        return result.project

    def create_project(self, name: str, description: str, owner_id: int):
        new_project = Project(name=name, description=description, owner_id=owner_id)
        self.db.add(new_project)
        self.db.commit()
        self.db.refresh(new_project)
        return new_project

    def update_project(
        self, project_id: int, name: str = None, description: str = None
    ):
        project = self.get_project_by_id(project_id)
        if not project:
            return None
        if name:
            project.name = name
        if description:
            project.description = description
        self.db.commit()
        self.db.refresh(project)
        return project

    def delete_project(self, project_id: int):
        project = self.get_project_by_id(project_id)
        if not project:
            return None
        self.db.delete(project)
        self.db.commit()
        return project
