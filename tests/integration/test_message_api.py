"""Integration tests for Message API endpoints."""

import pytest
from fastapi import status


class TestMessageAPI:
    """Test message sending and retrieval."""

    def _setup_discussion_with_seat(self, client) -> tuple[str, int, int]:
        """Helper: create user, discussion, and seat. Returns (token, disc_id, seat_id)."""
        # Register
        resp = client.post(
            "/api/auth/register",
            json={"email": "msg_test@example.com", "password": "securepass123"},
        )
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create discussion
        disc_resp = client.post(
            "/api/discussions",
            json={"title": "Message Test", "topic": "Test"},
            headers=headers,
        )
        disc_id = disc_resp.json()["id"]

        # Add a seat
        seat_resp = client.post(
            f"/api/discussions/{disc_id}/seats",
            json={
                "type": "expert",
                "display_name": "Speaker 1",
                "seat_order": 0,
            },
            headers=headers,
        )
        seat_id = seat_resp.json()["id"]

        return token, disc_id, seat_id

    def test_send_message(self, client):
        token, disc_id, seat_id = self._setup_discussion_with_seat(client)
        headers = {"Authorization": f"Bearer {token}"}

        response = client.post(
            f"/api/discussions/{disc_id}/messages?seat_id={seat_id}",
            json={"content": "Hello, this is my first message!"},
            headers=headers,
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["content"] == "Hello, this is my first message!"
        assert data["turn_order"] == 1
        assert data["discussion_id"] == disc_id
        assert data["seat_id"] == seat_id

    def test_list_messages(self, client):
        token, disc_id, seat_id = self._setup_discussion_with_seat(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Send a few messages
        for i in range(3):
            client.post(
                f"/api/discussions/{disc_id}/messages?seat_id={seat_id}",
                json={"content": f"Message {i+1}"},
                headers=headers,
            )

        # List messages
        response = client.get(f"/api/discussions/{disc_id}/messages")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 3
        assert len(data["items"]) == 3
        assert data["items"][0]["turn_order"] == 1
        assert data["items"][2]["turn_order"] == 3

    def test_message_empty_content(self, client):
        token, disc_id, seat_id = self._setup_discussion_with_seat(client)
        headers = {"Authorization": f"Bearer {token}"}

        response = client.post(
            f"/api/discussions/{disc_id}/messages?seat_id={seat_id}",
            json={"content": ""},
            headers=headers,
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_send_message_to_nonexistent_discussion(self, client):
        token, _, seat_id = self._setup_discussion_with_seat(client)
        headers = {"Authorization": f"Bearer {token}"}

        response = client.post(
            f"/api/discussions/99999/messages?seat_id={seat_id}",
            json={"content": "Ghost message"},
            headers=headers,
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND
