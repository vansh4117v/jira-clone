import pytest
from models.label import Label
from tests.conftest import make_label, make_project, auth_headers


class TestLabelCRUD:
    def test_create_label(self, client, user_headers, project):
        resp = client.post(f"/projects/{project.id}/labels", json={
            "name": "bug",
            "color": "#ff0000",
        }, headers=user_headers)
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "bug"
        assert body["color"] == "#ff0000"

    def test_list_labels(self, client, db, user, user_headers, project, label):
        resp = client.get(f"/projects/{project.id}/labels", headers=user_headers)
        assert resp.status_code == 200
        ids = [l["id"] for l in resp.json()]
        assert label.id in ids

    def test_add_label_to_task(self, client, db, user, user_headers, project, task, label):
        resp = client.post(f"/tasks/{task.id}/labels/{label.id}", headers=user_headers)
        assert resp.status_code == 200
        label_ids = [l["id"] for l in resp.json()["labels"]]
        assert label.id in label_ids

    def test_remove_label_from_task(self, client, db, user, user_headers, project, task, label):
        # First attach
        client.post(f"/tasks/{task.id}/labels/{label.id}", headers=user_headers)
        # Then detach
        resp = client.delete(f"/tasks/{task.id}/labels/{label.id}", headers=user_headers)
        assert resp.status_code == 200
        label_ids = [l["id"] for l in resp.json()["labels"]]
        assert label.id not in label_ids

    def test_label_access_requires_project_membership(self, client, db, user, user2, user2_headers, project, label):
        # user2 not a member
        resp = client.get(f"/projects/{project.id}/labels", headers=user2_headers)
        assert resp.status_code == 403
