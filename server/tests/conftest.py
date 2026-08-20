"""
conftest.py — shared fixtures for the Flowline test suite.

DB strategy: SQLite in-memory.
All enums use native_enum=False so SQLite is fine.
No ARRAY/JSONB/PG-native types detected in models.
"""

import pytest
from datetime import date, datetime, timezone, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from config.db import Base, get_db
from main import app
from models.user import User
from models.project import Project
from models.project_member import ProjectMember
from models.task import Task, TaskStatus, TaskPriority
from models.sprint import Sprint, SprintStatus
from models.comment import Comment
from models.label import Label
from models.invitation import Invitation, InvitationStatus
from models.notification import Notification
from services.hashing import HashingService
from services.token import TokenService

# SQLite in-memory engine for tests
SQLALCHEMY_TEST_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
)

# Enable FK enforcement in SQLite
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db():
    """Fresh DB session that rolls back after each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db):
    """TestClient with DB dependency overridden to use the test session."""

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


def make_user(db, email: str, name: str = "Test User", password: str = "password123") -> User:
    user = User(
        email=email,
        name=name,
        password_hash=HashingService.hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def auth_cookies(user: User) -> dict:
    """Return a cookies dict that authenticates the given user."""
    token = TokenService.create_access_token({"sub": user.email})
    return {"access_token": token}


# Keep the old name as an alias so test_sprints.py direct call still works
auth_headers = auth_cookies


@pytest.fixture()
def user(db) -> User:
    return make_user(db, "alice@example.com", "Alice")


@pytest.fixture()
def user2(db) -> User:
    return make_user(db, "bob@example.com", "Bob")


@pytest.fixture()
def user3(db) -> User:
    return make_user(db, "carol@example.com", "Carol")


@pytest.fixture()
def user_headers(user) -> dict:
    return auth_cookies(user)


@pytest.fixture()
def user2_headers(user2) -> dict:
    return auth_cookies(user2)


@pytest.fixture()
def user3_headers(user3) -> dict:
    return auth_cookies(user3)


def make_project(db, owner: User, name: str = "Test Project") -> Project:
    project = Project(name=name, description="A test project", created_by=owner.id)
    db.add(project)
    db.commit()
    # Add owner as member
    member = ProjectMember(project_id=project.id, user_id=owner.id, role="owner")
    db.add(member)
    db.commit()
    db.refresh(project)
    return project


@pytest.fixture()
def project(db, user) -> Project:
    return make_project(db, user)


def make_task(
    db,
    project: Project,
    creator: User,
    title: str = "Test Task",
    status: TaskStatus = TaskStatus.todo,
    parent_id: int | None = None,
    assignee_id: int | None = None,
) -> Task:
    task = Task(
        project_id=project.id,
        created_by=creator.id,
        title=title,
        status=status,
        priority=TaskPriority.medium,
        parent_id=parent_id,
        assignee_id=assignee_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@pytest.fixture()
def task(db, project, user) -> Task:
    return make_task(db, project, user)


def make_sprint(
    db,
    project: Project,
    name: str = "Sprint 1",
    status: SprintStatus = SprintStatus.planned,
) -> Sprint:
    today = date.today()
    sprint = Sprint(
        project_id=project.id,
        name=name,
        start_date=today,
        end_date=today + timedelta(days=14),
        status=status,
    )
    db.add(sprint)
    db.commit()
    db.refresh(sprint)
    return sprint


@pytest.fixture()
def sprint(db, project) -> Sprint:
    return make_sprint(db, project)


def make_label(db, project: Project, name: str = "bug", color: str = "#ff0000") -> Label:
    label = Label(project_id=project.id, name=name, color=color)
    db.add(label)
    db.commit()
    db.refresh(label)
    return label


@pytest.fixture()
def label(db, project) -> Label:
    return make_label(db, project)
