"""Integration tests for Auth API endpoints (§4)."""

import pytest
from fastapi import status


class TestAuthAPI:
    """Test authentication endpoints with refresh_token + logout."""

    def test_register_success(self, client):
        response = client.post(
            "/api/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "securepass123",
                "nickname": "NewUser",
            },
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["user"]["email"] == "newuser@example.com"
        assert data["user"]["nickname"] == "NewUser"
        assert data["token_type"] == "bearer"

    def test_register_duplicate_email(self, client):
        client.post("/api/auth/register", json={
            "email": "dup@example.com", "password": "securepass123",
        })
        response = client.post("/api/auth/register", json={
            "email": "dup@example.com", "password": "securepass123",
        })
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_register_invalid_email(self, client):
        response = client.post("/api/auth/register", json={
            "email": "not-an-email", "password": "securepass123",
        })
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_register_short_password(self, client):
        response = client.post("/api/auth/register", json={
            "email": "user@example.com", "password": "short",
        })
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_login_success_returns_refresh_token(self, client):
        client.post("/api/auth/register", json={
            "email": "login_test@example.com", "password": "securepass123",
        })
        response = client.post("/api/auth/login", json={
            "email": "login_test@example.com", "password": "securepass123",
        })
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    def test_login_wrong_password(self, client):
        client.post("/api/auth/register", json={
            "email": "wrongpw@example.com", "password": "securepass123",
        })
        response = client.post("/api/auth/login", json={
            "email": "wrongpw@example.com", "password": "wrong_password",
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_nonexistent_user(self, client):
        response = client.post("/api/auth/login", json={
            "email": "nobody@example.com", "password": "securepass123",
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_refresh_token(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "refresh_test@example.com", "password": "securepass123",
        })
        refresh = resp.json()["refresh_token"]

        response = client.post("/api/auth/refresh", json={
            "refresh_token": refresh,
        })
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data

    def test_refresh_with_access_token_rejected(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "bad_refresh@example.com", "password": "securepass123",
        })
        access = resp.json()["access_token"]

        response = client.post("/api/auth/refresh", json={
            "refresh_token": access,  # Wrong type
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_logout(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "logout_test@example.com", "password": "securepass123",
        })
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        response = client.post("/api/auth/logout", headers=headers)
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"] == "Logged out successfully"

    def test_protected_route_without_auth(self, client):
        response = client.post("/api/experts/apply", json={})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_protected_route_with_valid_token(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "auth_test@example.com", "password": "securepass123",
        })
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        response = client.get("/api/experts/me", headers=headers)
        assert response.status_code == status.HTTP_404_NOT_FOUND
