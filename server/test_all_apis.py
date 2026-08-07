import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Set test environment
os.environ["DATABASE_URL"] = "sqlite:///./test_api_suite.db"

from config.db import Base, get_db
from main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_api_suite.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True, scope="module")
def setup_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("test_api_suite.db"):
        os.remove("test_api_suite.db")


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello World"}


def test_task_hierarchy_and_edgecases():
    # Setup User & Project
    res_reg = client.post(
        "/auth/register",
        json={"email": "dev@example.com", "password": "password123", "name": "Dev"},
    )
    user_id = res_reg.json()["user"]["id"]
    token = res_reg.json()["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res_proj = client.post(
        "/projects",
        json={"name": "Edgecase Project", "description": "Testing tasks edge cases"},
        headers=headers,
    )
    proj_id = res_proj.json()["id"]

    # 1. Create Top-level Task A with assignee validated by UserService
    res_taskA = client.post(
        f"/projects/{proj_id}/tasks",
        json={
            "title": "Task A (Top Level)",
            "project_id": proj_id,
            "status": "todo",
            "assignee_id": user_id,
        },
        headers=headers,
    )
    assert res_taskA.status_code == 201
    taskA_id = res_taskA.json()["id"]

    # Invalid assignee test
    res_invalid_assignee = client.post(
        f"/projects/{proj_id}/tasks",
        json={
            "title": "Invalid Assignee Task",
            "project_id": proj_id,
            "assignee_id": 99999,
        },
        headers=headers,
    )
    assert res_invalid_assignee.status_code == 404

    # 2. Create Direct Subtask B under Task A
    res_subtaskB = client.post(
        f"/projects/{proj_id}/tasks",
        json={
            "title": "Subtask B (Child of A)",
            "project_id": proj_id,
            "parent_id": taskA_id,
            "status": "todo",
        },
        headers=headers,
    )
    assert res_subtaskB.status_code == 201
    subtaskB_id = res_subtaskB.json()["id"]

    # 3. UNLINK TEST: Remove parent from Subtask B (parent_id = None)
    res_unlink = client.patch(
        f"/tasks/{subtaskB_id}",
        json={"parent_id": None},
        headers=headers,
    )
    assert res_unlink.status_code == 200
    assert res_unlink.json()["parent_id"] is None

    # Verify Subtask B still exists as a top-level task
    res_get_unlinked = client.get(f"/tasks/{subtaskB_id}", headers=headers)
    assert res_get_unlinked.status_code == 200
    assert res_get_unlinked.json()["id"] == subtaskB_id

    # Re-attach Subtask B to Task A
    client.patch(f"/tasks/{subtaskB_id}", json={"parent_id": taskA_id}, headers=headers)

    # 4. EDGE CASE: Attempt to create Subtask C under Subtask B (nesting depth 2 -> MUST FAIL with 400)
    res_subtaskC = client.post(
        f"/projects/{proj_id}/tasks",
        json={
            "title": "Subtask C (Child of B - Invalid)",
            "project_id": proj_id,
            "parent_id": subtaskB_id,
            "status": "todo",
        },
        headers=headers,
    )
    assert res_subtaskC.status_code == 400

    # 5. EDGE CASE: Attempt to turn Task A into its own parent (MUST FAIL with 400)
    res_self_parent = client.patch(
        f"/tasks/{taskA_id}",
        json={"parent_id": taskA_id},
        headers=headers,
    )
    assert res_self_parent.status_code == 400

    # 6. EDGE CASE: Attempt to turn Task A (which has child Subtask B) into a subtask (MUST FAIL with 400)
    res_taskD = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Task D", "project_id": proj_id},
        headers=headers,
    )
    taskD_id = res_taskD.json()["id"]

    res_turn_into_subtask = client.patch(
        f"/tasks/{taskA_id}",
        json={"parent_id": taskD_id},
        headers=headers,
    )
    assert res_turn_into_subtask.status_code == 400

    # 7. EDGE CASE: Cannot create subtask for a DONE task
    client.patch(f"/tasks/{taskD_id}", json={"status": "done"}, headers=headers)
    res_subtask_done = client.post(
        f"/projects/{proj_id}/tasks",
        json={
            "title": "Subtask under done task",
            "project_id": proj_id,
            "parent_id": taskD_id,
        },
        headers=headers,
    )
    assert res_subtask_done.status_code == 400

    # 8. CASCADE DELETION TEST: Deleting Task A MUST automatically delete Subtask B
    res_del_taskA = client.delete(f"/tasks/{taskA_id}", headers=headers)
    assert res_del_taskA.status_code == 200

    # Verify Task A deleted
    res_get_A = client.get(f"/tasks/{taskA_id}", headers=headers)
    assert res_get_A.status_code == 404

    # Verify Subtask B deleted automatically via cascade
    res_get_B = client.get(f"/tasks/{subtaskB_id}", headers=headers)
    assert res_get_B.status_code == 404


def test_label_functionality():
    # Setup User & Project
    res_reg = client.post(
        "/auth/register",
        json={"email": "labeluser@example.com", "password": "password123", "name": "Label User"},
    )
    token = res_reg.json()["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res_proj = client.post(
        "/projects",
        json={"name": "Label Test Project", "description": "Testing label APIs"},
        headers=headers,
    )
    proj_id = res_proj.json()["id"]

    # 1. Create Label
    res_create_label = client.post(
        f"/projects/{proj_id}/labels",
        json={"name": "Bug", "color": "#FF0000"},
        headers=headers,
    )
    assert res_create_label.status_code == 201
    label_id = res_create_label.json()["id"]
    assert res_create_label.json()["name"] == "Bug"
    assert res_create_label.json()["color"] == "#FF0000"

    # Duplicate label creation should fail
    res_dup_label = client.post(
        f"/projects/{proj_id}/labels",
        json={"name": "Bug", "color": "#FF0000"},
        headers=headers,
    )
    assert res_dup_label.status_code == 400

    # 2. Get Project Labels
    res_get_labels = client.get(f"/projects/{proj_id}/labels", headers=headers)
    assert res_get_labels.status_code == 200
    assert len(res_get_labels.json()) == 1

    # 3. Create Task
    res_task = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Fix Login Crash", "project_id": proj_id},
        headers=headers,
    )
    task_id = res_task.json()["id"]

    # 4. Attach Label to Task
    res_attach = client.post(
        f"/tasks/{task_id}/labels/{label_id}",
        headers=headers,
    )
    assert res_attach.status_code == 200
    assert len(res_attach.json()["labels"]) == 1
    assert res_attach.json()["labels"][0]["id"] == label_id

    # 5. Detach Label from Task
    res_detach = client.delete(
        f"/tasks/{task_id}/labels/{label_id}",
        headers=headers,
    )
    assert res_detach.status_code == 200
    assert len(res_detach.json()["labels"]) == 0

    # 6. Delete Label
    res_del_label = client.delete(f"/labels/{label_id}", headers=headers)
    assert res_del_label.status_code == 200

    # Verify Label deleted
    res_get_labels_after = client.get(f"/projects/{proj_id}/labels", headers=headers)
    assert len(res_get_labels_after.json()) == 0
