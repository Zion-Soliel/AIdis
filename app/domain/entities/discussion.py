"""Discussion aggregate root with state machine."""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.enums.discussion_status import DiscussionStatus
from app.domain.enums.discussion_visibility import DiscussionVisibility
from app.domain.exceptions.discussion import DiscussionStatusTransitionError


@dataclass
class Discussion:
    """Discussion aggregate root.

    Contains:
    - DiscussionSeat collection (seats)
    - Message collection (message stream)
    - AnalysisEvent collection (analysis event stream)
    - One-to-one with DiscussionSummary
    """

    id: int | None
    title: str
    description: str
    topic: str
    status: DiscussionStatus
    max_seats: int
    visibility: DiscussionVisibility
    created_by: int
    started_at: datetime | None = None
    ended_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def transition_to(self, target: DiscussionStatus) -> None:
        """Transition discussion to a new status.

        Automatically records started_at when entering LIVE,
        and ended_at when entering ENDED.

        Raises:
            DiscussionStatusTransitionError: If the transition is invalid.
        """
        if not self.status.can_transition_to(target):
            raise DiscussionStatusTransitionError(
                current=self.status.value,
                target=target.value,
            )
        self.status = target
        now = datetime.now(timezone.utc)
        if target == DiscussionStatus.LIVE:
            self.started_at = now
        elif target == DiscussionStatus.ENDED:
            self.ended_at = now
        self.updated_at = now

    @property
    def is_live(self) -> bool:
        return self.status == DiscussionStatus.LIVE

    @property
    def is_editable(self) -> bool:
        """Only draft and scheduled discussions can be edited."""
        return self.status in (DiscussionStatus.DRAFT, DiscussionStatus.SCHEDULED)

    @property
    def is_public(self) -> bool:
        return self.visibility == DiscussionVisibility.PUBLIC
