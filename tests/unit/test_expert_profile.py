"""Unit tests for ExpertProfile entity with persona fields (§3)."""

from app.domain.entities.expert_profile import ExpertProfile
from app.domain.enums.expert_status import ExpertStatus


class TestExpertProfile:
    """Test ExpertProfile business logic."""

    def _make_profile(self, status=ExpertStatus.PENDING):
        return ExpertProfile(
            id=1,
            user_id=2,
            real_name="Test Expert",
            title="Professor",
            bio="A test bio",
            expertise_tags=["test"],
            status=status,
            core_viewpoints="AI should be regulated.",
            debate_style="Data-driven and calm.",
            signature_phrases="Let me clarify...",
        )

    def test_approve_sets_review_trail(self):
        profile = self._make_profile()
        profile.approve(reviewer_id=10)

        assert profile.status == ExpertStatus.APPROVED
        assert profile.reviewed_by == 10
        assert profile.reviewed_at is not None
        assert profile.is_approved is True

    def test_reject_sets_cooldown_trail(self):
        profile = self._make_profile()
        profile.reject(reviewer_id=10, reason="Insufficient credentials")

        assert profile.status == ExpertStatus.REJECTED
        assert profile.reviewed_by == 10
        assert profile.reviewed_at is not None
        assert profile.rejected_at is not None
        assert profile.rejection_reason == "Insufficient credentials"
        assert profile.is_approved is False

    def test_persona_fields_persist(self):
        profile = self._make_profile()
        assert profile.core_viewpoints == "AI should be regulated."
        assert profile.debate_style == "Data-driven and calm."
        assert profile.signature_phrases == "Let me clarify..."

    def test_is_pending(self):
        profile = self._make_profile(ExpertStatus.PENDING)
        assert profile.is_pending is True
        assert profile.is_approved is False
