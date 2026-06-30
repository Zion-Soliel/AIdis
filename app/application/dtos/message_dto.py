"""Message DTOs — Create, Read."""

from pydantic import BaseModel, Field


class MessageCreateDTO(BaseModel):
    """Request DTO for sending a message."""
    content: str = Field(..., min_length=1, max_length=5000)


class MessageReadDTO(BaseModel):
    """Response DTO for a message."""
    id: int
    discussion_id: int
    seat_id: int
    content: str
    turn_order: int
    created_at: str
