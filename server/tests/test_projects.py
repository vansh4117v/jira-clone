import pytest
from tests.conftest import make_project, make_user, auth_headers


class TestProjectCRUD:
    def test_create_project(self, client, user_headers):
        resp = client.post("/projects", json={
            "name": "My Project",
            "description": "Test description",
        }, headers=user_headers)
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "My Project"
        assert "id" in body

    def test_create_project_missing_name(self, client, user_headers):
        resp = client.post("/projects", json={"description": "no name"}, headers=user_headers)
        assert resp.status_code == 422

    def test_list_projects(self, client, user_headers, project):
        resp = client.get("/projects", headers=user_headers)
        assert resp.status_code == 200
        ids = [p["id"] for p in resp.json()]
        assert project.id in ids

    def test_get_project(self, client, user_headers, project):
        resp = client.get(f"/projects/{project.id}", headers=user_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == project.id

    def test_update_project(self, client, user_headers, project):
        resp = client.patch(f"/projects/{project.id}", json={
            "name": "Updated Name",
        }, headers=user_headers)
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Name"

    def test_delete_project(self, client, db, user, user_headers):
        p = make_project(db, user, "To Delete")
        resp = client.delete(f"/projects/{p.id}", headers=user_headers)
        assert resp.status_code == 200

    def test_get_nonexistent_project(self, client, user_headers):
        resp = client.get("/projects/999999", headers=user_headers)
        assert resp.status_code == 404

    def test_project_with_no_tasks_returns_empty_array(self, client, user_headers, project):
        resp = client.get(f"/projects/{project.id}/tasks", headers=user_headers)
        assert resp.status_code == 200
        assert resp.json() == []


class TestProjectPermissions:
    def test_non_member_cannot_get_project(self, client, user2_headers, project):
        resp = client.get(f"/projects/{project.id}", headers=user2_headers)
        assert resp.status_code == 403

    def test_non_member_cannot_get_tasks(self, client, user2_headers, project):
        resp = client.get(f"/projects/{project.id}/tasks", headers=user2_headers)
        assert resp.status_code == 403

    def test_non_owner_cannot_delete_project(self, client, db, user, user2, user2_headers):
        p = make_project(db, user)
        from models.project_member import ProjectMember
        member = ProjectMember(project_id=p.id, user_id=user2.id, role="member")
        db.add(member)
        db.commit()
        resp = client.delete(f"/projects/{p.id}", headers=user2_headers)
        assert resp.status_code == 403

    def test_owner_can_remove_member(self, client, db, user, user2, user_headers):
        p = make_project(db, user)
        from models.project_member import ProjectMember
        db.add(ProjectMember(project_id=p.id, user_id=user2.id, role="member"))
        db.commit()
        resp = client.delete(f"/projects/{p.id}/members/{user2.id}", headers=user_headers)
        assert resp.status_code == 200

    def test_cannot_remove_project_owner(self, client, db, user, user_headers):
        p = make_project(db, user)
        resp = client.delete(f"/projects/{p.id}/members/{user.id}", headers=user_headers)
        assert resp.status_code == 400
