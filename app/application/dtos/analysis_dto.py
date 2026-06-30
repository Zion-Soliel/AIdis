"""Analysis DTOs — Read models."""

from pydantic import BaseModel


class AnalysisEventReadDTO(BaseModel):
    """Response DTO for an analysis event."""
    id: int
    discussion_id: int
    message_id: int
    type: str
    severity: float
    summary: str
    related_seat_ids: list[int]
    created_at: str


class DiscussionSummaryReadDTO(BaseModel):
    """Response DTO for discussion summary."""
    id: int
    discussion_id: int
    key_agreements: list[str]
    key_disagreements: list[str]
    overall_sentiment: str
    highlights: list[str]
    created_at: str
