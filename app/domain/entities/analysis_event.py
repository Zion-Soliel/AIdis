"""AnalysisEvent entity — part of Discussion aggregate."""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.enums.analysis_event_type import AnalysisEventType


@dataclass
class AnalysisEvent:
    """AI real-time analysis product for a single Message.

    related_seat_ids is stored as JSON array in the database.
    """

    id: int | None
    discussion_id: int
    message_id: int
    type: AnalysisEventType
    severity: float  # Range [0, 1]
    summary: str
    related_seat_ids: list[int] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self):
        if not 0.0 <= self.severity <= 1.0:
            raise ValueError(f"Severity must be in [0, 1], got {self.severity}")
