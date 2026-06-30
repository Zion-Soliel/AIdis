"""Integration tests for Expert matching and persona endpoints (§10, §11.2)."""

import pytest
from fastapi import status


class TestExpertMatching:
    """Test expert matching and persona supplement endpoints."""

    def test_list_experts_with_tags(self, client):
        response = client.get("/api/experts?tags=伦理学,人工智能&limit=10")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert "total" in data
        # Each item should have match_score
        for item in data["items"]:
            assert "match_score" in item

    def test_list_experts_with_exclude_ids(self, client):
        response = client.get(
            "/api/experts?exclude_discussion_ids=1,2,3&limit=10"
        )
        assert response.status_code == status.HTTP_200_OK

    def test_persona_update_requires_auth(self, client):
        response = client.put("/api/experts/me/persona", json={
            "core_viewpoints": "Test",
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
