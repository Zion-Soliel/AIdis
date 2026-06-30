"""Discussion status enumeration with state machine definition."""

from enum import StrEnum


class DiscussionStatus(StrEnum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    LIVE = "live"
    ENDED = "ended"
    ARCHIVED = "archived"

    @classmethod
    def allowed_transitions(cls) -> dict["DiscussionStatus", list["DiscussionStatus"]]:
        """Define the state machine: which transitions are allowed from each status."""
        return {
            cls.DRAFT: [cls.SCHEDULED, cls.ARCHIVED],
            cls.SCHEDULED: [cls.LIVE, cls.DRAFT, cls.ARCHIVED],
            cls.LIVE: [cls.ENDED],
            cls.ENDED: [cls.ARCHIVED],
            cls.ARCHIVED: [],  # Terminal state
        }

    def can_transition_to(self, target: "DiscussionStatus") -> bool:
        """Check if transition from current status to target is valid."""
        allowed = self.allowed_transitions().get(self, [])
        return target in allowed
