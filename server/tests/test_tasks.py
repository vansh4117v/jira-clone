import pytest
from tests.conftest import make_task, make_project, auth_headers
from models.task import TaskStatus


class TestTaskCRUD:
    def test_create_task(self, client, user_headers, project):
        resp = client.post(f"/projects/{project.id}/tasks", json={
            "title": "New Task",
            "description": "Task description",
            "status": "todo",
            "priority": "high",
        }, cookies=user_headers)
        assert resp.status_code == 201
        body = resp.json()
        assert body["title"] == "New Task"
        assert body["priority"] == "high"

    def test_create_task_missing_title(self, client, user_headers, project):
        resp = client.post(f"/projects/{project.id}/tasks", json={
            "description": "No title here",
        }, cookies=user_headers)
        assert resp.status_code == 422

    def test_create_task_invalid_status(self, client, user_headers, project):
        resp = client.post(f"/projects/{project.id}/tasks", json={
            "title": "Bad Status Task",
            "status": "invalid_status",
        }, cookies=user_headers)
        assert resp.status_code == 422

    def test_get_task(self, client, user_headers, task):
        resp = client.get(f"/tasks/{task.id}", cookies=user_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == task.id

    def test_update_task_status(self, client, user_headers, task):
        resp = client.patch(f"/tasks/{task.id}", json={"status": "in_progress"}, cookies=user_headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "in_progress"

    def test_delete_task(self, client, db, user, user_headers, project):
        t = make_task(db, project, user, "To Delete")
        resp = client.delete(f"/tasks/{t.id}", cookies=user_headers)
        assert resp.status_code == 200

    def test_get_nonexistent_task(self, client, user_headers):
        resp = client.get("/tasks/999999", cookies=user_headers)
        assert resp.status_code == 404

    def test_task_access_requires_project_membership(self, client, db, user, user2, user2_headers):
        p = make_project(db, user)
        t = make_task(db, p, user)
        resp = client.get(f"/tasks/{t.id}", cookies=user2_headers)
        assert resp.status_code == 403


class TestSubtaskDepthGuard:
    def test_create_subtask_ok(self, client, user_headers, project, task):
        resp = client.post(f"/projects/{project.id}/tasks", json={
            "title": "Subtask",
            "parent_id": task.id,
        }, cookies=user_headers)
        assert resp.status_code == 201
        assert resp.json()["parent_id"] == task.id

    def test_cannot_create_subtask_of_subtask(self, client, db, user, user_headers, project, task):
        sub_resp = client.post(f"/projects/{project.id}/tasks", json={
            "title": "Level 1 Subtask",
            "parent_id": task.id,
        }, cookies=user_headers)
        subtask_id = sub_resp.json()["id"]

        resp = client.post(f"/projects/{project.id}/tasks", json={
            "title": "Level 2 Subtask",
            "parent_id": subtask_id,
        }, cookies=user_headers)
        assert resp.status_code == 400

    def test_cannot_create_subtask_for_done_task(self, client, db, user, user_headers, project):
        done_task = make_task(db, project, user, "Done Task", status=TaskStatus.done)
        resp = client.post(f"/projects/{project.id}/tasks", json={
            "title": "Subtask of Done",
            "parent_id": done_task.id,
        }, cookies=user_headers)
        assert resp.status_code == 400
