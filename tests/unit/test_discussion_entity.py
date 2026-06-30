"""Unit tests for Discussion entity and state machine."""

import pytest

from app.domain.entities.discussion import Discussion
from app.domain.enums.discussion_status import DiscussionStatus
from app.domain.enums.discussion_visibility import DiscussionVisibility
from app.domain.exceptions.discussion import DiscussionStatusTransitionError


class TestDiscussionStateMachine:
    """Test Discussion status state machine transitions."""

    def _make_discussion(self, status: DiscussionStatus) -> Discussion:
        return Discussion(
            id=1,
            title="Test",
            description="",
            topic="Test Topic",
            status=status,
            max_seats=6,
            visibility=DiscussionVisibility.PUBLIC,
            created_by=1,
        )

    def test_valid_transition_draft_to_scheduled(self):
        d = self._make_discussion(DiscussionStatus.DRAFT)
        d.transition_to(DiscussionStatus.SCHEDULED)
        assert d.status == DiscussionStatus.SCHEDULED

    def test_valid_transition_scheduled_to_live(self):
        d = self._make_discussion(DiscussionStatus.SCHEDULED)
        d.transition_to(DiscussionStatus.LIVE)
        assert d.status == DiscussionStatus.LIVE

    def test_valid_transition_live_to_ended(self):
        d = self._make_discussion(DiscussionStatus.LIVE)
        d.transition_to(DiscussionStatus.ENDED)
        assert d.status == DiscussionStatus.ENDED

    def test_valid_transition_ended_to_archived(self):
        d = self._make_discussion(DiscussionStatus.ENDED)
        d.transition_to(DiscussionStatus.ARCHIVED)
        assert d.status == DiscussionStatus.ARCHIVED

    def test_invalid_transition_live_to_draft(self):
        d = self._make_discussion(DiscussionStatus.LIVE)
        with pytest.raises(DiscussionStatusTransitionError):
            d.transition_to(DiscussionStatus.DRAFT)

    def test_invalid_transition_archived_to_any(self):
        d = self._make_discussion(DiscussionStatus.ARCHIVED)
        for target in DiscussionStatus:
            if target != DiscussionStatus.ARCHIVED:
                with pytest.raises(DiscussionStatusTransitionError):
                    d.transition_to(target)

    def test_can_transition_to(self):
        assert DiscussionStatus.DRAFT.can_transition_to(
            DiscussionStatus.SCHEDULED
        ) is True
        assert DiscussionStatus.DRAFT.can_transition_to(
            DiscussionStatus.LIVE
        ) is False
        assert DiscussionStatus.ARCHIVED.can_transition_to(
            DiscussionStatus.DRAFT
        ) is False

    def test_is_editable(self):
        d = self._make_discussion(DiscussionStatus.DRAFT)
        assert d.is_editable is True

        d.status = DiscussionStatus.LIVE
        assert d.is_editable is False
