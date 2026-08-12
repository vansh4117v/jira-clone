import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Set test environment
os.environ["DATABASE_URL"] = "sqlite:///./test_api_suite.db"

from config.db import Base, get_db
from main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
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


@pytest.fixture(autouse=True, scope="function")
def setup_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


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


def test_comment_functionality():
    # 1. Setup Users & Project & Task
    res_user1 = client.post(
        "/auth/register",
        json={"email": "comm_user1@example.com", "password": "password123", "name": "Commenter One"},
    )
    token1 = res_user1.json()["token"]["access_token"]
    headers1 = {"Authorization": f"Bearer {token1}"}

    res_user2 = client.post(
        "/auth/register",
        json={"email": "comm_user2@example.com", "password": "password123", "name": "Commenter Two"},
    )
    token2 = res_user2.json()["token"]["access_token"]
    headers2 = {"Authorization": f"Bearer {token2}"}

    res_proj = client.post(
        "/projects",
        json={"name": "Comment Project", "description": "Testing comment APIs"},
        headers=headers1,
    )
    proj_id = res_proj.json()["id"]

    res_task = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Commentable Task", "project_id": proj_id},
        headers=headers1,
    )
    task_id = res_task.json()["id"]

    # 2. Add User 2 to Project so User 2 has task access
    res_inv = client.post(
        f"/projects/{proj_id}/invitations",
        json={"email": "comm_user2@example.com", "role": "member"},
        headers=headers1,
    )
    inv_token = res_inv.json()["token"]
    client.post(f"/invitations/{inv_token}/accept", headers=headers2)

    # 3. Create Comment as User 1
    res_c1 = client.post(
        f"/tasks/{task_id}/comments",
        json={"content": "First comment by User 1"},
        headers=headers1,
    )
    assert res_c1.status_code == 201
    c1_data = res_c1.json()
    assert c1_data["content"] == "First comment by User 1"
    assert c1_data["user"]["name"] == "Commenter One"
    c1_id = c1_data["id"]

    # 4. Create Comment as User 2
    res_c2 = client.post(
        f"/tasks/{task_id}/comments",
        json={"content": "Second comment by User 2"},
        headers=headers2,
    )
    assert res_c2.status_code == 201
    c2_id = res_c2.json()["id"]

    # 5. Get Comments for Task
    res_list = client.get(f"/tasks/{task_id}/comments", headers=headers1)
    assert res_list.status_code == 200
    comments = res_list.json()
    assert len(comments) == 2
    assert comments[0]["content"] == "First comment by User 1"
    assert comments[1]["content"] == "Second comment by User 2"

    # 6. User 2 attempts to delete User 1's comment -> Should fail with 403
    res_forbidden_del = client.delete(
        f"/tasks/{task_id}/comments/{c1_id}",
        headers=headers2,
    )
    assert res_forbidden_del.status_code == 403

    # 7. User 1 deletes their own comment -> 200 OK
    res_del_ok = client.delete(
        f"/tasks/{task_id}/comments/{c1_id}",
        headers=headers1,
    )
    assert res_del_ok.status_code == 200

    # 8. Get Comments again -> Only User 2's comment remains
    res_list_after = client.get(f"/tasks/{task_id}/comments", headers=headers1)
    assert len(res_list_after.json()) == 1
    assert res_list_after.json()[0]["id"] == c2_id


def test_history_and_notification_flow():
    from models.notification import Notification
    from models.task_history import TaskHistory

    # 1. Setup User A, User B, User C & Project
    userA = client.post("/auth/register", json={"email": "userA@example.com", "password": "password123", "name": "User A"}).json()
    userB = client.post("/auth/register", json={"email": "userB@example.com", "password": "password123", "name": "User B"}).json()
    userC = client.post("/auth/register", json={"email": "userC@example.com", "password": "password123", "name": "User C"}).json()

    userA_id, tokenA = userA["user"]["id"], userA["token"]["access_token"]
    userB_id, tokenB = userB["user"]["id"], userB["token"]["access_token"]
    userC_id, tokenC = userC["user"]["id"], userC["token"]["access_token"]

    headersA = {"Authorization": f"Bearer {tokenA}"}
    headersB = {"Authorization": f"Bearer {tokenB}"}
    headersC = {"Authorization": f"Bearer {tokenC}"}

    # Project created by User A
    proj = client.post("/projects", json={"name": "HN Project", "description": "Flow test"}, headers=headersA).json()
    proj_id = proj["id"]

    # Add User B and User C to project
    for email, token in [("userB@example.com", tokenB), ("userC@example.com", tokenC)]:
        inv = client.post(f"/projects/{proj_id}/invitations", json={"email": email, "role": "member"}, headers=headersA).json()
        client.post(f"/invitations/{inv['token']}/accept", headers={"Authorization": f"Bearer {token}"})

    # 2. Task created by A and assigned to B
    task = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Test Task HN", "project_id": proj_id, "assignee_id": userB_id, "status": "todo", "priority": "medium"},
        headers=headersA,
    ).json()
    task_id = task["id"]

    db = TestingSessionLocal()

    # Verify notification for B on task creation/assignment (created by A, assigned to B)
    notifs_b = db.query(Notification).filter(Notification.user_id == userB_id).all()
    assert len(notifs_b) >= 1
    # User A should NOT have notification for creating the task
    notifs_a = db.query(Notification).filter(Notification.user_id == userA_id).all()
    assert len(notifs_a) == 0

    # 3. User A updates task status from 'todo' to 'in_progress'
    client.patch(f"/tasks/{task_id}", json={"status": "in_progress"}, headers=headersA)

    # Check History: recorded by A
    history1 = db.query(TaskHistory).filter(TaskHistory.task_id == task_id, TaskHistory.field_name == "status").first()
    assert history1 is not None
    assert history1.old_value == "todo"
    assert history1.new_value == "in_progress"
    assert history1.user_id == userA_id

    # Check Notifications: sent to B, NOT sent to A
    notifs_b_after = db.query(Notification).filter(Notification.user_id == userB_id).all()
    notifs_a_after = db.query(Notification).filter(Notification.user_id == userA_id).all()
    assert len(notifs_b_after) == 2  # creation assignment + status change update
    assert len(notifs_a_after) == 0  # A made the change, so no notification

    # 4. User C updates task priority from 'medium' to 'high'
    client.patch(f"/tasks/{task_id}", json={"priority": "high"}, headers=headersC)

    # Check History: recorded by C
    history2 = db.query(TaskHistory).filter(TaskHistory.task_id == task_id, TaskHistory.field_name == "priority").first()
    assert history2 is not None
    assert history2.old_value == "medium"
    assert history2.new_value == "high"
    assert history2.user_id == userC_id

    # 5. User A re-assigns task from B to C
    client.patch(f"/tasks/{task_id}", json={"assignee_id": userC_id}, headers=headersA)

    # 6. Test GET /tasks/{task_id}/history API endpoint
    res_hist = client.get(f"/tasks/{task_id}/history", headers=headersA)
    assert res_hist.status_code == 200
    histories = res_hist.json()
    assert len(histories) == 3

    # Newest first:
    # 1. assignee_id change: User B -> User C
    assert histories[0]["field_name"] == "assignee_id"
    assert histories[0]["old_value"] == "User B"
    assert histories[0]["new_value"] == "User C"
    assert histories[0]["user"]["name"] == "User A"

    # 2. priority change: medium -> high
    assert histories[1]["field_name"] == "priority"
    assert histories[1]["old_value"] == "medium"
    assert histories[1]["new_value"] == "high"
    assert histories[1]["user"]["name"] == "User C"

    # 3. status change: todo -> in_progress
    assert histories[2]["field_name"] == "status"
    assert histories[2]["old_value"] == "todo"
    assert histories[2]["new_value"] == "in_progress"
    assert histories[2]["user"]["name"] == "User A"

    db.close()


def test_notification_endpoints():
    # 1. Setup User 1 and User 2
    u1 = client.post("/auth/register", json={"email": "notif1@example.com", "password": "password123", "name": "Notif User 1"}).json()
    u2 = client.post("/auth/register", json={"email": "notif2@example.com", "password": "password123", "name": "Notif User 2"}).json()

    u1_id, token1 = u1["user"]["id"], u1["token"]["access_token"]
    u2_id, token2 = u2["user"]["id"], u2["token"]["access_token"]

    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}

    proj = client.post("/projects", json={"name": "Notif Project", "description": "Test"}, headers=headers1).json()
    proj_id = proj["id"]

    inv = client.post(f"/projects/{proj_id}/invitations", json={"email": "notif2@example.com", "role": "member"}, headers=headers1).json()
    client.post(f"/invitations/{inv['token']}/accept", headers=headers2)

    # 2. User 1 creates task assigned to User 2 -> generates notification for User 2
    t = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Notif Task", "project_id": proj_id, "assignee_id": u2_id},
        headers=headers1,
    ).json()

    # User 1 updates task -> generates 2nd notification for User 2
    client.patch(f"/tasks/{t['id']}", json={"status": "in_progress"}, headers=headers1)

    # 3. GET /notifications for User 2
    res_get = client.get("/notifications", headers=headers2)
    assert res_get.status_code == 200
    notifs = res_get.json()
    assert len(notifs) >= 2
    assert notifs[0]["is_read"] is False

    # 4. PATCH /notifications/{id} by owner (User 2)
    notif_id = notifs[0]["id"]
    res_patch = client.patch(f"/notifications/{notif_id}", headers=headers2)
    assert res_patch.status_code == 200
    assert res_patch.json()["is_read"] is True

    # 5. PATCH /notifications/{id} by non-owner (User 1) -> 403
    res_forbidden = client.patch(f"/notifications/{notif_id}", headers=headers1)
    assert res_forbidden.status_code == 403

    # 6. PATCH /notifications/read-all by User 2
    res_read_all = client.patch("/notifications/read-all", headers=headers2)
    assert res_read_all.status_code == 200
    all_notifs = res_read_all.json()
    assert all(n["is_read"] is True for n in all_notifs)


@pytest.mark.anyio
async def test_due_tasks_cron_job():
    from datetime import datetime, timedelta, timezone
    from models.notification import Notification
    from models.task import Task
    from services.due_task_cron import DueTaskCronService

    # 1. Register User and create project
    u = client.post("/auth/register", json={"email": "cronuser@example.com", "password": "password123", "name": "Cron User"}).json()
    u_id, token = u["user"]["id"], u["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    proj = client.post("/projects", json={"name": "Cron Proj", "description": "Test"}, headers=headers).json()
    proj_id = proj["id"]

    now = datetime.now(timezone.utc)
    due_12h = now + timedelta(hours=12)
    due_48h = now + timedelta(hours=48)

    # Task 1: Due in 12h, status='todo' -> SHOULD be picked up
    t1 = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Due Soon Task", "project_id": proj_id, "assignee_id": u_id, "due_date": due_12h.isoformat(), "status": "todo"},
        headers=headers,
    ).json()

    # Task 2: Due in 48h, status='todo' -> SHOULD NOT be picked up
    t2 = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Far Due Task", "project_id": proj_id, "assignee_id": u_id, "due_date": due_48h.isoformat(), "status": "todo"},
        headers=headers,
    ).json()

    # Task 3: Due in 5h, status='done' -> SHOULD NOT be picked up
    t3 = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Completed Task", "project_id": proj_id, "assignee_id": u_id, "due_date": due_12h.isoformat(), "status": "done"},
        headers=headers,
    ).json()

    db = TestingSessionLocal()
    cron_service = DueTaskCronService(db)
    count = await cron_service.run_due_tasks_check()

    assert count >= 1

    notifs = db.query(Notification).filter(Notification.user_id == u_id, Notification.task_id == t1["id"]).all()
    assert len(notifs) == 1
    assert "due within 24 hours" in notifs[0].message

    # Verify no notification for 48h task or done task
    notif_t2 = db.query(Notification).filter(Notification.user_id == u_id, Notification.task_id == t2["id"]).all()
    assert len(notif_t2) == 0

    notif_t3 = db.query(Notification).filter(Notification.user_id == u_id, Notification.task_id == t3["id"]).all()
    assert len(notif_t3) == 0

    db.close()


def test_project_search_endpoint():
    # 1. Setup User & Project
    u = client.post("/auth/register", json={"email": "searchuser@example.com", "password": "password123", "name": "Search User"}).json()
    token = u["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    proj = client.post("/projects", json={"name": "Search Proj", "description": "Search test"}, headers=headers).json()
    proj_id = proj["id"]

    # 2. Create tasks with specific titles and descriptions
    t1 = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Fix OAuth Authentication Bug", "description": "Token refresh issue in Auth module", "project_id": proj_id},
        headers=headers,
    ).json()

    t2 = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Design Dashboard UI", "description": "Create Kanban board mockups", "project_id": proj_id},
        headers=headers,
    ).json()

    # 3. Search for "OAuth" -> returns t1
    res1 = client.get(f"/projects/{proj_id}/search?q=OAuth", headers=headers)
    assert res1.status_code == 200
    results1 = res1.json()
    assert len(results1) == 1
    assert results1[0]["id"] == t1["id"]

    # 4. Search for "board" -> returns t2 (matches description)
    res2 = client.get(f"/projects/{proj_id}/search?q=board", headers=headers)
    assert res2.status_code == 200
    results2 = res2.json()
    assert len(results2) == 1
    assert results2[0]["id"] == t2["id"]

    # 5. Search for empty string -> returns empty list
    res_empty = client.get(f"/projects/{proj_id}/search?q=", headers=headers)
    assert res_empty.status_code == 200
    assert len(res_empty.json()) == 0


def test_sprint_functionality_and_business_rules():
    from models.notification import Notification
    from models.task_history import TaskHistory

    # 1. Setup Users & Projects
    u1 = client.post("/auth/register", json={"email": "sprint_owner@example.com", "password": "password123", "name": "Sprint Owner"}).json()
    u2 = client.post("/auth/register", json={"email": "sprint_member@example.com", "password": "password123", "name": "Sprint Member"}).json()

    token1 = u1["token"]["access_token"]
    token2 = u2["token"]["access_token"]
    u1_id = u1["user"]["id"]
    u2_id = u2["user"]["id"]

    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}

    proj = client.post("/projects", json={"name": "Sprint Project", "description": "Sprint testing"}, headers=headers1).json()
    proj_id = proj["id"]

    proj2 = client.post("/projects", json={"name": "Other Project", "description": "Other project"}, headers=headers1).json()
    proj2_id = proj2["id"]

    # Add u2 to project 1
    inv = client.post(f"/projects/{proj_id}/invitations", json={"email": "sprint_member@example.com", "role": "member"}, headers=headers1).json()
    client.post(f"/invitations/{inv['token']}/accept", headers=headers2)

    # 2. Create Sprint 1 (defaults to status="planned")
    res_s1 = client.post(
        f"/projects/{proj_id}/sprints",
        json={"name": "Sprint 1", "goal": "Initial release", "start_date": "2026-08-01", "end_date": "2026-08-15"},
        headers=headers2,  # member can create sprint
    )
    assert res_s1.status_code == 201
    s1 = res_s1.json()
    assert s1["name"] == "Sprint 1"
    assert s1["status"] == "planned"
    s1_id = s1["id"]

    # Create Sprint 2
    res_s2 = client.post(
        f"/projects/{proj_id}/sprints",
        json={"name": "Sprint 2", "goal": "Next release", "start_date": "2026-08-16", "end_date": "2026-08-31"},
        headers=headers1,
    )
    assert res_s2.status_code == 201
    s2_id = res_s2.json()["id"]

    # Create Sprint in Project 2
    res_s_proj2 = client.post(
        f"/projects/{proj2_id}/sprints",
        json={"name": "Proj2 Sprint", "start_date": "2026-08-01", "end_date": "2026-08-15"},
        headers=headers1,
    )
    s_proj2_id = res_s_proj2.json()["id"]

    # 3. GET /projects/{id}/sprints
    res_list_sprints = client.get(f"/projects/{proj_id}/sprints", headers=headers2)
    assert res_list_sprints.status_code == 200
    assert len(res_list_sprints.json()) == 2

    # 4. PATCH /sprints/{id} (update details)
    res_patch_s1 = client.patch(
        f"/sprints/{s1_id}",
        json={"goal": "Updated goal"},
        headers=headers2,
    )
    assert res_patch_s1.status_code == 200
    assert res_patch_s1.json()["goal"] == "Updated goal"

    # 5. Start Sprint 1 (POST /sprints/{id}/start)
    res_start_s1 = client.post(f"/sprints/{s1_id}/start", headers=headers2)
    assert res_start_s1.status_code == 200
    assert res_start_s1.json()["status"] == "active"

    # 6. Rule 1: Attempt to start Sprint 2 while Sprint 1 is active -> 400 Error
    res_start_s2_fail = client.post(f"/sprints/{s2_id}/start", headers=headers1)
    assert res_start_s2_fail.status_code == 400
    assert "Complete the current active sprint before starting a new one" in res_start_s2_fail.json()["detail"]

    # 7. Create Tasks
    t1 = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Task 1", "project_id": proj_id, "assignee_id": u2_id, "status": "in_progress"},
        headers=headers1,
    ).json()
    t1_id = t1["id"]

    t2 = client.post(
        f"/projects/{proj_id}/tasks",
        json={"title": "Task 2 (Done)", "project_id": proj_id, "assignee_id": u2_id, "status": "done"},
        headers=headers1,
    ).json()
    t2_id = t2["id"]

    # 8. GET /projects/{id}/backlog (both tasks should be in backlog currently as sprint_id is NULL)
    res_backlog = client.get(f"/projects/{proj_id}/backlog", headers=headers2)
    assert res_backlog.status_code == 200
    backlog_ids = [t["id"] for t in res_backlog.json()]
    assert t1_id in backlog_ids
    assert t2_id in backlog_ids

    # 9. Rule 6: Move Task 1 & Task 2 into Sprint 1 via PATCH /tasks/{id}/sprint
    res_move_t1 = client.patch(f"/tasks/{t1_id}/sprint", json={"sprint_id": s1_id}, headers=headers1)
    assert res_move_t1.status_code == 200
    assert res_move_t1.json()["sprint_id"] == s1_id

    res_move_t2 = client.patch(f"/tasks/{t2_id}/sprint", json={"sprint_id": s1_id}, headers=headers1)
    assert res_move_t2.status_code == 200
    assert res_move_t2.json()["sprint_id"] == s1_id

    # Rule 6 Edge case: Attempt to move Task 1 to Sprint in Proj2 -> 400 Error
    res_cross_proj = client.patch(f"/tasks/{t1_id}/sprint", json={"sprint_id": s_proj2_id}, headers=headers1)
    assert res_cross_proj.status_code == 400
    assert "Target sprint does not belong to the same project" in res_cross_proj.json()["detail"]

    # Check GET /projects/{id}/tasks?sprint_id=s1_id
    res_filtered = client.get(f"/projects/{proj_id}/tasks?sprint_id={s1_id}", headers=headers2)
    assert res_filtered.status_code == 200
    filtered_ids = [t["id"] for t in res_filtered.json()]
    assert t1_id in filtered_ids and t2_id in filtered_ids

    # GET /sprints/{id} detail including tasks
    res_s1_detail = client.get(f"/sprints/{s1_id}", headers=headers2)
    assert res_s1_detail.status_code == 200
    assert len(res_s1_detail.json()["tasks"]) == 2

    # Move Task 1 back to backlog via PATCH /tasks/{id}/sprint (sprint_id=None)
    res_unmove_t1 = client.patch(f"/tasks/{t1_id}/sprint", json={"sprint_id": None}, headers=headers1)
    assert res_unmove_t1.status_code == 200
    assert res_unmove_t1.json()["sprint_id"] is None

    # Re-add Task 1 to Sprint 1
    client.patch(f"/tasks/{t1_id}/sprint", json={"sprint_id": s1_id}, headers=headers1)

    # 10. Rule 4: Complete Sprint 1 (POST /sprints/{id}/complete)
    # Task 1 is 'in_progress' -> returned to backlog (sprint_id=NULL) + TaskHistory + Notification for u2
    # Task 2 is 'done' -> remains in Sprint 1
    res_complete_s1 = client.post(f"/sprints/{s1_id}/complete", headers=headers1)
    assert res_complete_s1.status_code == 200
    assert res_complete_s1.json()["status"] == "completed"

    # Check Task 1 sprint_id is now None (back in backlog)
    t1_after = client.get(f"/tasks/{t1_id}", headers=headers1).json()
    assert t1_after["sprint_id"] is None

    # Check Task 2 sprint_id is still s1_id
    t2_after = client.get(f"/tasks/{t2_id}", headers=headers1).json()
    assert t2_after["sprint_id"] == s1_id

    # Check TaskHistory for Task 1
    hist_t1 = client.get(f"/tasks/{t1_id}/history", headers=headers1).json()
    sprint_hist = [h for h in hist_t1 if h["field_name"] == "sprint"]
    assert len(sprint_hist) >= 1
    latest_hist = sprint_hist[0]
    assert latest_hist["old_value"] == "Sprint 1"
    assert latest_hist["new_value"] == "Backlog"

    # Check Notification for User 2
    db = TestingSessionLocal()
    notif = db.query(Notification).filter(
        Notification.user_id == u2_id,
        Notification.task_id == t1_id,
        Notification.type == Notification.type.property.columns[0].type.enum_class.UPDATE if hasattr(Notification.type.property.columns[0].type, 'enum_class') else "update"
    ).order_by(Notification.id.desc()).first()
    if not notif:
        notifs = db.query(Notification).filter(Notification.user_id == u2_id, Notification.task_id == t1_id).all()
        notif = [n for n in notifs if "backlog" in n.message][0]
    assert notif is not None
    assert "moved back to backlog" in notif.message
    db.close()

    # Now Sprint 1 is completed. Start Sprint 2 should succeed!
    res_start_s2_ok = client.post(f"/sprints/{s2_id}/start", headers=headers1)
    assert res_start_s2_ok.status_code == 200
    assert res_start_s2_ok.json()["status"] == "active"

    # 11. Rule 5 & Permissions: Delete Sprint 2
    # User 2 (member, not owner) attempts to delete Sprint 2 -> 403 Forbidden
    res_del_s2_forbidden = client.delete(f"/sprints/{s2_id}", headers=headers2)
    assert res_del_s2_forbidden.status_code == 403

    # Move Task 1 into Sprint 2
    client.patch(f"/tasks/{t1_id}/sprint", json={"sprint_id": s2_id}, headers=headers1)

    # User 1 (owner) deletes Sprint 2 -> 200 OK
    res_del_s2_ok = client.delete(f"/sprints/{s2_id}", headers=headers1)
    assert res_del_s2_ok.status_code == 200

    # Verify Task 1 sprint_id set back to None (Rule 5: tasks not deleted)
    t1_final = client.get(f"/tasks/{t1_id}", headers=headers1).json()
    assert t1_final["sprint_id"] is None

    # 12. Test Edge Cases & Validations
    # Invalid dates: end_date < start_date
    res_bad_dates = client.post(
        f"/projects/{proj_id}/sprints",
        json={"name": "Bad Sprint", "start_date": "2026-08-20", "end_date": "2026-08-10"},
        headers=headers1,
    )
    assert res_bad_dates.status_code == 400
    assert "end_date cannot be before start_date" in res_bad_dates.json()["detail"]

    # Re-starting completed sprint (Sprint 1 is completed) -> 400 Bad Request
    res_restart = client.post(f"/sprints/{s1_id}/start", headers=headers1)
    assert res_restart.status_code == 400
    assert "Cannot start a completed sprint" in res_restart.json()["detail"]

    # Assigning task to completed sprint (Sprint 1 is completed) -> 400 Bad Request
    res_assign_completed = client.patch(f"/tasks/{t1_id}/sprint", json={"sprint_id": s1_id}, headers=headers1)
    assert res_assign_completed.status_code == 400
    assert "Cannot assign tasks to a completed sprint" in res_assign_completed.json()["detail"]








