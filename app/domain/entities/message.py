"""Message entity — part of Discussion aggregate."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Message:
    """Content snapshot from a DiscussionSeat.

    turn_order auto-increments within a Discussion.
    """

    id: int | None
    discussion_id: int
    seat_id: int
    content: str
    turn_order: int
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
