"""Unit tests for ExpertProfile entity."""

from app.domain.entities.expert_profile import ExpertProfile
from app.domain.enums.expert_status import ExpertStatus


class TestExpertProfile:
    """Test ExpertProfile business logic."""

    def test_approve_sets_review_trail(self):
        profile = ExpertProfile(
            id=1,
            user_id=2,
            real_name="Test Expert",
            title="Professor",
            bio="A test bio",
            expertise_tags=["test"],
            status=ExpertStatus.PENDING,
        )
        profile.approve(reviewer_id=10)

        assert profile.status == ExpertStatus.APPROVED
        assert profile.reviewed_by == 10
        assert profile.reviewed_at is not None
        assert profile.is_approved is True

    def test_reject_sets_review_trail(self):
        profile = ExpertProfile(
            id=1,
            user_id=2,
            real_name="Test Expert",
            title="Professor",
            bio="A test bio",
            expertise_tags=["test"],
            status=ExpertStatus.PENDING,
        )
        profile.reject(reviewer_id=10)

        assert profile.status == ExpertStatus.REJECTED
        assert profile.reviewed_by == 10
        assert profile.reviewed_at is not None
        assert profile.is_approved is False
