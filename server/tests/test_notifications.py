import pytest
from models.notification import Notification, NotificationType


class TestNotifications:
    def _seed(self, db, user, task, msg="Test notification"):
        notif = Notification(
            user_id=user.id,
            task_id=task.id,
            type=NotificationType.SYSTEM,
            message=msg,
            is_read=False,
        )
        db.add(notif)
        db.commit()
        db.refresh(notif)
        return notif

    def test_get_notifications(self, client, db, user, user_headers, task):
        self._seed(db, user, task)
        resp = client.get("/notifications", cookies=user_headers)
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    def test_get_notifications_unauthenticated(self, client):
        resp = client.get("/notifications")
        assert resp.status_code == 401

    def test_mark_all_read(self, client, db, user, user_headers, task):
        self._seed(db, user, task)
        resp = client.patch("/notifications/read-all", cookies=user_headers)
        assert resp.status_code == 200
        assert all(n["is_read"] for n in resp.json())
