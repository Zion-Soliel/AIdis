"""Integration tests for health check and error response format.

Per system-config-ops-doc-part1.md §4.4, part2.md §7.
"""

import pytest
from fastapi import status


class TestHealthAPI:
    """Test health check endpoint."""

    def test_health_returns_ok(self, client):
        response = client.get("/health")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "status" in data
        assert "db" in data
        assert data["status"] in ("ok", "degraded")

    def test_error_response_format(self, client):
        """Verify unified error response structure."""
        response = client.post("/api/auth/login", json={
            "email": "nobody@example.com",
            "password": "wrong",
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        data = response.json()
        assert "error" in data
        assert "code" in data["error"]
        assert "message" in data["error"]
        assert "request_id" in data["error"]

    def test_validation_error_format(self, client):
        """Pydantic validation errors use unified format."""
        response = client.post("/api/auth/register", json={
            "email": "not-an-email",
            "password": "short",
        })
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "error" in data
        assert "request_id" in data["error"]

    def test_x_request_id_header(self, client):
        """Response includes X-Request-ID header."""
        response = client.get("/health")
        assert "X-Request-ID" in response.headers
