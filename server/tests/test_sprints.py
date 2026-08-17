import pytest
from datetime import date, timedelta
from sqlalchemy import select

from models.sprint import Sprint, SprintStatus
from models.task import Task, TaskStatus
from tests.conftest import make_sprint, make_task, auth_headers


class TestSprintCRUD:
    def test_create_sprint(self, client, user_headers, project):
        today = date.today()
        resp = client.post(f"/projects/{project.id}/sprints", json={
            "name": "Sprint Alpha",
            "start_date": str(today),
            "end_date": str(today + timedelta(days=14)),
        }, headers=user_headers)
        assert resp.status_code == 201
        assert resp.json()["status"] == "planned"

    def test_create_sprint_end_before_start_rejected(self, client, user_headers, project):
        today = date.today()
        resp = client.post(f"/projects/{project.id}/sprints", json={
            "name": "Bad Dates",
            "start_date": str(today),
            "end_date": str(today - timedelta(days=1)),
        }, headers=user_headers)
        assert resp.status_code == 400

    def test_list_sprints(self, client, user_headers, project, sprint):
        resp = client.get(f"/projects/{project.id}/sprints", headers=user_headers)
        assert resp.status_code == 200
        ids = [s["id"] for s in resp.json()]
        assert sprint.id in ids

    def test_delete_sprint(self, client, db, user, user_headers, project):
        s = make_sprint(db, project, "To Delete")
        resp = client.delete(f"/sprints/{s.id}", headers=user_headers)
        assert resp.status_code == 200

    def test_non_owner_cannot_delete_sprint(self, client, db, user, user2, project, sprint):
        from models.project_member import ProjectMember
        db.add(ProjectMember(project_id=project.id, user_id=user2.id, role="member"))
        db.commit()
        headers = auth_headers(user2)
        resp = client.delete(f"/sprints/{sprint.id}", headers=headers)
        assert resp.status_code == 403


class TestSprintLifecycle:
    def test_start_sprint(self, client, user_headers, sprint):
        resp = client.post(f"/sprints/{sprint.id}/start", headers=user_headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "active"

    def test_cannot_start_second_active_sprint(self, client, db, user, user_headers, project):
        s1 = make_sprint(db, project, "Sprint 1", SprintStatus.active)
        s2 = make_sprint(db, project, "Sprint 2")
        resp = client.post(f"/sprints/{s2.id}/start", headers=user_headers)
        assert resp.status_code == 400

    def test_complete_sprint_moves_non_done_tasks_to_backlog(self, client, db, user, user_headers, project):
        s = make_sprint(db, project, "Active Sprint", SprintStatus.active)
        todo_task = make_task(db, project, user, "Todo Task", status=TaskStatus.todo)
        done_task = make_task(db, project, user, "Done Task", status=TaskStatus.done)
        todo_task.sprint_id = s.id
        done_task.sprint_id = s.id
        db.commit()

        resp = client.post(f"/sprints/{s.id}/complete", headers=user_headers)
        assert resp.status_code == 200

        db.expire_all()
        assert db.execute(select(Task).where(Task.id == todo_task.id)).scalar_one().sprint_id is None
        assert db.execute(select(Task).where(Task.id == done_task.id)).scalar_one().sprint_id == s.id

    def test_cannot_complete_planned_sprint(self, client, db, user, user_headers, project):
        s = make_sprint(db, project, "Planned")
        resp = client.post(f"/sprints/{s.id}/complete", headers=user_headers)
        assert resp.status_code == 400
