"""DiscussionSeat entity — part of Discussion aggregate."""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.enums.seat_type import SeatType


@dataclass
class DiscussionSeat:
    """Abstract seat within a Discussion.

    Can reference either an ExpertProfile (type=expert) or an AIConfig (type=ai).
    seat_order must be unique within a Discussion.
    """

    id: int | None
    discussion_id: int
    type: SeatType
    expert_id: int | None
    ai_config_id: int | None
    display_name: str
    seat_order: int
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self):
        # Validation is lenient at creation time — downstream modules
        # (演播厅系统) enforce seat-to-profile binding at runtime.
        if self.type == SeatType.EXPERT and self.ai_config_id is not None:
            raise ValueError("Expert seat must not have ai_config_id")
        if self.type == SeatType.AI and self.expert_id is not None:
            raise ValueError("AI seat must not have expert_id")

    @property
    def is_expert_seat(self) -> bool:
        return self.type == SeatType.EXPERT

    @property
    def is_ai_seat(self) -> bool:
        return self.type == SeatType.AI
