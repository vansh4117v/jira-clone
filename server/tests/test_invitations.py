import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

from models.invitation import Invitation, InvitationStatus
from models.project_member import ProjectMember


def _seed_invitation(db, project, inviter, email, token="tok", status=InvitationStatus.pending, days=7):
    inv = Invitation(
        email=email,
        project_id=project.id,
        invited_by=inviter.id,
        token=token,
        status=status,
        expires_at=datetime.now(timezone.utc) + timedelta(days=days),
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


class TestInvitationFlow:
    def test_create_invitation(self, client, user_headers, project):
        with patch("services.email.EmailService.send_invitation_email", new_callable=AsyncMock):
            resp = client.post(
                f"/projects/{project.id}/invitations",
                json={"email": "newmember@example.com"},
                headers=user_headers,
            )
        assert resp.status_code == 201
        assert resp.json()["status"] == "pending"

    def test_cannot_invite_self(self, client, user, user_headers, project):
        with patch("services.email.EmailService.send_invitation_email", new_callable=AsyncMock):
            resp = client.post(
                f"/projects/{project.id}/invitations",
                json={"email": user.email},
                headers=user_headers,
            )
        assert resp.status_code == 400

    def test_cannot_create_duplicate_active_invitation(self, client, db, user, user_headers, project):
        _seed_invitation(db, project, user, "dup@example.com", token="tok1")
        with patch("services.email.EmailService.send_invitation_email", new_callable=AsyncMock):
            resp = client.post(
                f"/projects/{project.id}/invitations",
                json={"email": "dup@example.com"},
                headers=user_headers,
            )
        assert resp.status_code == 400

    def test_accept_invitation(self, client, db, user, user2, project, user2_headers):
        inv = _seed_invitation(db, project, user, user2.email, token="accepttok")
        resp = client.post("/invitations/accepttok/accept", headers=user2_headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "accepted"

    def test_accept_already_accepted_fails(self, client, db, user, user2, project, user2_headers):
        _seed_invitation(db, project, user, user2.email, token="alreadytok", status=InvitationStatus.accepted)
        resp = client.post("/invitations/alreadytok/accept", headers=user2_headers)
        assert resp.status_code == 400

    def test_accept_expired_invitation_fails(self, client, db, user, user2, project, user2_headers):
        _seed_invitation(db, project, user, user2.email, token="expiredtok", days=-1)
        resp = client.post("/invitations/expiredtok/accept", headers=user2_headers)
        assert resp.status_code == 400
