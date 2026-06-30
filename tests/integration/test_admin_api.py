"""Integration tests for Admin API endpoints (§11.3)."""

import pytest
from fastapi import status


class TestAdminAPI:
    """Test admin review and user management endpoints."""

    def _register_and_login(self, client, email: str, password: str = "securepass123"):
        resp = client.post("/api/auth/register", json={
            "email": email, "password": password,
        })
        return resp.json()["access_token"]

    def test_admin_list_experts_requires_admin(self, client):
        token = self._register_and_login(client, "regular@test.com")
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/admin/experts", headers=headers)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_list_users_requires_admin(self, client):
        token = self._register_and_login(client, "user2@test.com")
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/admin/users", headers=headers)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_approve_reject_flow(self, client):
        # Create admin user via API registration + direct role upgrade
        admin_resp = client.post("/api/auth/register", json={
            "email": "admin@ai-roundtable.dev", "password": "admin123",
        })
        admin_token = admin_resp.json()["access_token"]

        # Upgrade to admin directly in DB
        import os
        from app.infrastructure.db.connection import get_connection
        from app.infrastructure.repositories.user_repo import UserRepository
        from app.domain.enums.user_role import UserRole
        conn = get_connection(os.environ.get("DATABASE_URL"))
        user_repo = UserRepository(conn)
        admin_user = user_repo.find_by_email("admin@ai-roundtable.dev")
        admin_user.role = UserRole.ADMIN
        user_repo.update(admin_user)
        conn.commit()

        # Re-login as admin
        resp = client.post("/api/auth/login", json={
            "email": "admin@ai-roundtable.dev", "password": "admin123",
        })
        admin_token = resp.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        # Register regular user and apply
        user_resp = client.post("/api/auth/register", json={
            "email": "applicant@test.com", "password": "securepass123",
        })
        user_token = user_resp.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {user_token}"}

        apply_resp = client.post("/api/experts/apply", json={
            "real_name": "Applicant Name",
            "title": "Researcher",
            "bio": "This is a bio for the applicant with sufficient length.",
            "expertise_tags": ["伦理学", "人工智能"],
        }, headers=user_headers)
        assert apply_resp.status_code == status.HTTP_201_CREATED
        expert_id = apply_resp.json()["id"]

        # Admin: approve
        approve_resp = client.post(
            f"/api/admin/experts/{expert_id}/approve", headers=admin_headers
        )
        assert approve_resp.status_code == status.HTTP_200_OK
        assert approve_resp.json()["status"] == "approved"

        # Verify via public profile
        profile_resp = client.get(f"/api/experts/{expert_id}")
        assert profile_resp.status_code == status.HTTP_200_OK
