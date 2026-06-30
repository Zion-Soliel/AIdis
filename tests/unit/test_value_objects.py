"""Unit tests for value objects."""

import pytest

from app.domain.value_objects.email import Email
from app.domain.value_objects.expertise_tags import ExpertiseTags


class TestEmail:
    """Test Email value object."""

    def test_valid_email(self):
        email = Email("test@example.com")
        assert str(email) == "test@example.com"

    def test_invalid_email_raises(self):
        with pytest.raises(ValueError):
            Email("not-an-email")
        with pytest.raises(ValueError):
            Email("")
        with pytest.raises(ValueError):
            Email("@missing-local.com")

    def test_case_insensitive_equality(self):
        e1 = Email("Test@Example.com")
        e2 = Email("test@example.com")
        assert e1 == e2
        assert hash(e1) == hash(e2)


class TestExpertiseTags:
    """Test ExpertiseTags value object."""

    def test_deduplication(self):
        tags = ExpertiseTags(["AI", "ai", "  ML  ", "ml"])
        assert tags.tags == ["ai", "ml"]

    def test_sorted(self):
        tags = ExpertiseTags(["b", "a", "c"])
        assert tags.tags == ["a", "b", "c"]

    def test_empty_tags(self):
        tags = ExpertiseTags([])
        assert len(tags) == 0
        assert not tags

    def test_contains(self):
        tags = ExpertiseTags(["Machine Learning", "NLP"])
        assert "machine learning" in tags
        assert "nlp" in tags
        assert "unknown" not in tags

    def test_json_roundtrip(self):
        original = ExpertiseTags(["Ethics", "Logic", "AI"])
        json_str = original.to_json()
        restored = ExpertiseTags.from_json(json_str)
        assert original.tags == restored.tags
