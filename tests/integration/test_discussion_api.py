"""Integration tests for Discussion API endpoints."""

import pytest
from fastapi import status


class TestDiscussionAPI:
    """Test discussion CRUD endpoints."""

    def _register_and_login(self, client, email: str, nickname: str = "") -> str:
        resp = client.post("/api/auth/register", json={
            "email": email, "password": "securepass123", "nickname": nickname,
        })
        return resp.json()["access_token"]

    def test_create_discussion(self, client):
        token = self._register_and_login(client, "creator@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        response = client.post("/api/discussions", json={
            "title": "AI Ethics Debate",
            "topic": "AI Regulation",
            "description": "Should AI be regulated?",
            "max_seats": 4,
            "visibility": "public",
        }, headers=headers)
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["title"] == "AI Ethics Debate"
        assert data["status"] == "draft"

    def test_list_discussions(self, client):
        token = self._register_and_login(client, "lister@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        client.post("/api/discussions", json={
            "title": "Test", "topic": "Test",
        }, headers=headers)

        response = client.get("/api/discussions")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] >= 1

    def test_get_discussion_detail(self, client):
        token = self._register_and_login(client, "detail@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = client.post("/api/discussions", json={
            "title": "Detail Test", "topic": "Testing",
        }, headers=headers)
        disc_id = create_resp.json()["id"]

        response = client.get(f"/api/discussions/{disc_id}")
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["title"] == "Detail Test"
        assert "seats" in response.json()

    def test_update_discussion(self, client):
        token = self._register_and_login(client, "updater@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = client.post("/api/discussions", json={
            "title": "Old Title", "topic": "Test",
        }, headers=headers)
        disc_id = create_resp.json()["id"]

        response = client.put(f"/api/discussions/{disc_id}", json={
            "title": "New Title", "status": "scheduled",
        }, headers=headers)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["title"] == "New Title"
        assert data["status"] == "scheduled"

    def test_update_discussion_forbidden(self, client):
        token_a = self._register_and_login(client, "owner@example.com")
        token_b = self._register_and_login(client, "intruder@example.com")

        create_resp = client.post("/api/discussions", json={
            "title": "Owned", "topic": "Test",
        }, headers={"Authorization": f"Bearer {token_a}"})
        disc_id = create_resp.json()["id"]

        response = client.put(f"/api/discussions/{disc_id}", json={
            "title": "Hacked",
        }, headers={"Authorization": f"Bearer {token_b}"})
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_delete_discussion(self, client):
        token = self._register_and_login(client, "deleter@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = client.post("/api/discussions", json={
            "title": "To Delete", "topic": "Test",
        }, headers=headers)
        disc_id = create_resp.json()["id"]

        response = client.delete(f"/api/discussions/{disc_id}", headers=headers)
        assert response.status_code == status.HTTP_204_NO_CONTENT

        response = client.get(f"/api/discussions/{disc_id}")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_add_seat_to_discussion(self, client):
        token = self._register_and_login(client, "seat_owner@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = client.post("/api/discussions", json={
            "title": "Seat Test", "topic": "Test",
        }, headers=headers)
        disc_id = create_resp.json()["id"]

        response = client.post(f"/api/discussions/{disc_id}/seats", json={
            "type": "expert", "display_name": "Expert Seat 1", "seat_order": 0,
        }, headers=headers)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["display_name"] == "Expert Seat 1"

    def test_add_duplicate_seat_order(self, client):
        token = self._register_and_login(client, "dup_seat@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = client.post("/api/discussions", json={
            "title": "Dup Seat Test", "topic": "Test",
        }, headers=headers)
        disc_id = create_resp.json()["id"]

        client.post(f"/api/discussions/{disc_id}/seats", json={
            "type": "expert", "display_name": "Seat A", "seat_order": 0,
        }, headers=headers)

        response = client.post(f"/api/discussions/{disc_id}/seats", json={
            "type": "expert", "display_name": "Seat B", "seat_order": 0,
        }, headers=headers)
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_invalid_status_transition(self, client):
        token = self._register_and_login(client, "status_test@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = client.post("/api/discussions", json={
            "title": "Status Test", "topic": "Test",
        }, headers=headers)
        disc_id = create_resp.json()["id"]

        response = client.put(f"/api/discussions/{disc_id}", json={
            "status": "live",
        }, headers=headers)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
