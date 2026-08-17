import pytest
from tests.conftest import make_user, auth_headers


class TestRegister:
    def test_register_success(self, client):
        resp = client.post("/auth/register", json={
            "email": "newuser@example.com",
            "name": "New User",
            "password": "securepassword",
        })
        assert resp.status_code == 201
        body = resp.json()
        assert "token" in body
        assert body["user"]["email"] == "newuser@example.com"
        assert "password" not in body["user"]

    def test_register_duplicate_email_rejected(self, client, user):
        resp = client.post("/auth/register", json={
            "email": user.email,
            "name": "Duplicate",
            "password": "password123",
        })
        assert resp.status_code == 400

    def test_register_missing_fields(self, client):
        resp = client.post("/auth/register", json={"email": "x@x.com"})
        assert resp.status_code == 422


class TestLogin:
    def test_login_success(self, client, user):
        resp = client.post("/auth/login", data={
            "username": user.email,
            "password": "password123",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"

    def test_login_wrong_password(self, client, user):
        resp = client.post("/auth/login", data={
            "username": user.email,
            "password": "wrongpassword",
        })
        assert resp.status_code == 401

    def test_login_unknown_email(self, client):
        resp = client.post("/auth/login", data={
            "username": "nobody@example.com",
            "password": "password123",
        })
        assert resp.status_code == 401


class TestProtectedRoutes:
    def test_me_with_valid_token(self, client, user, user_headers):
        resp = client.get("/auth/me", headers=user_headers)
        assert resp.status_code == 200
        assert resp.json()["email"] == user.email

    def test_me_without_token(self, client):
        resp = client.get("/auth/me")
        assert resp.status_code == 401

    def test_me_with_invalid_token(self, client):
        resp = client.get("/auth/me", headers={"Authorization": "Bearer garbage.token.here"})
        assert resp.status_code == 401

    def test_projects_without_token(self, client):
        resp = client.get("/projects")
        assert resp.status_code == 401
