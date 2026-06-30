"""DiscussionSummary entity — one-to-one with Discussion."""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.enums.sentiment import Sentiment


@dataclass
class DiscussionSummary:
    """Structured aggregation after a Discussion ends.

    One-to-one relationship with Discussion (unique discussion_id).
    """

    id: int | None
    discussion_id: int
    key_agreements: list[str]  # JSON array in DB
    key_disagreements: list[str]  # JSON array in DB
    overall_sentiment: Sentiment
    highlights: list[str]  # JSON array in DB
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
