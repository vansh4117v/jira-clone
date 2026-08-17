import pytest
from models.comment import Comment
from tests.conftest import auth_headers


class TestCommentCRUD:
    def test_create_comment(self, client, user_headers, task):
        resp = client.post(f"/tasks/{task.id}/comments", json={"content": "Hello world"}, headers=user_headers)
        assert resp.status_code == 201
        assert resp.json()["content"] == "Hello world"

    def test_create_comment_missing_content(self, client, user_headers, task):
        resp = client.post(f"/tasks/{task.id}/comments", json={}, headers=user_headers)
        assert resp.status_code == 422

    def test_list_comments(self, client, db, user, user_headers, task):
        db.add(Comment(task_id=task.id, user_id=user.id, content="First comment"))
        db.commit()
        resp = client.get(f"/tasks/{task.id}/comments", headers=user_headers)
        assert resp.status_code == 200
        assert any(c["content"] == "First comment" for c in resp.json())

    def test_delete_comment_by_author(self, client, db, user, user_headers, task):
        comment = Comment(task_id=task.id, user_id=user.id, content="To delete")
        db.add(comment)
        db.commit()
        resp = client.delete(f"/tasks/{task.id}/comments/{comment.id}", headers=user_headers)
        assert resp.status_code == 200

    def test_delete_comment_by_non_author_forbidden(self, client, db, user, user2, project, task):
        from models.project_member import ProjectMember
        db.add(ProjectMember(project_id=project.id, user_id=user2.id, role="member"))
        db.commit()
        comment = Comment(task_id=task.id, user_id=user.id, content="Not yours")
        db.add(comment)
        db.commit()
        resp = client.delete(f"/tasks/{task.id}/comments/{comment.id}", headers=auth_headers(user2))
        assert resp.status_code == 403
