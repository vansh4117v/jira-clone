from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from models.project import Project
from models.project_member import ProjectMember


class ProjectService:
    def __init__(self, db: Session):
        self.db = db

    def get_projects_for_user(self, user_id: int) -> list[Project]:
        subquery = select(ProjectMember.project_id).where(
            ProjectMember.user_id == user_id
        )
        return (
            self.db.execute(
                select(Project)
                .where((Project.created_by == user_id) | (Project.id.in_(subquery)))
                .distinct()
            )
            .scalars()
            .all()
        )

    def check_project_membership(self, project_id: int, user_id: int) -> Project | None:
        result = self.db.execute(
            select(ProjectMember)
            .where(
                ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
            )
            .options(joinedload(ProjectMember.project))
        ).scalar_one_or_none()
        if not result:
            return None
        return result.project

    def get_project_by_id(self, project_id: int) -> Project | None:
        return self.db.execute(
            select(Project).where(Project.id == project_id)
        ).scalar_one_or_none()

    def create_project(self, name: str, description: str, owner_id: int):
        new_project = Project(
            name=name,
            description=description,
            created_by=owner_id,
        )
        self.db.add(new_project)
        self.db.commit()
        self.add_project_member(new_project.id, owner_id, role="owner")
        self.db.refresh(new_project)
        return new_project

    def update_project(
        self, project: Project, name: str = None, description: str = None
    ):
        if not project:
            return None
        if name is not None:
            project.name = name
        if description is not None:
            project.description = description
        self.db.commit()
        self.db.refresh(project)
        return project

    def delete_project(self, project: Project):
        if not project:
            return None
        self.db.delete(project)
        self.db.commit()
        return project

    def get_project_members(self, project_id: int) -> list[ProjectMember]:
        project_members = (
            self.db.execute(
                select(ProjectMember)
                .options(joinedload(ProjectMember.user))
                .where(ProjectMember.project_id == project_id)
            )
            .scalars()
            .all()
        )
        return project_members

    def remove_project_member(
        self, project_id: int, user_id: int
    ) -> ProjectMember | None:
        project_member = self.db.execute(
            select(ProjectMember)
            .options(joinedload(ProjectMember.user))
            .where(
                ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
            )
        ).scalar_one_or_none()
        if not project_member:
            return None
        self.db.delete(project_member)
        self.db.commit()
        return project_member

    def add_project_member(
        self, project_id: int, user_id: int, role: str = "member"
    ) -> ProjectMember:
        existing = self.db.execute(
            select(ProjectMember)
            .options(joinedload(ProjectMember.user))
            .where(
                ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
            )
        ).scalar_one_or_none()
        if existing:
            return existing

        new_member = ProjectMember(
            project_id=project_id,
            user_id=user_id,
            role=role,
        )
        self.db.add(new_member)
        self.db.commit()
        self.db.refresh(new_member)
        return new_member
