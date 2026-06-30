"""Discussion DTOs — Create, Read, Update."""

from pydantic import BaseModel, Field


class DiscussionCreateDTO(BaseModel):
    """Request DTO for creating a discussion."""
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    topic: str = Field(..., min_length=1, max_length=200)
    max_seats: int = Field(default=6, ge=2, le=20)
    visibility: str = Field(default="public")


class DiscussionUpdateDTO(BaseModel):
    """Request DTO for updating discussion metadata."""
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=2000)
    topic: str | None = Field(None, min_length=1, max_length=200)
    max_seats: int | None = Field(None, ge=2, le=20)
    visibility: str | None = None
    status: str | None = None  # State machine transition


class DiscussionReadDTO(BaseModel):
    """Response DTO for discussion."""
    id: int
    title: str
    description: str
    topic: str
    status: str
    max_seats: int
    visibility: str
    created_by: int
    created_at: str
    updated_at: str


class DiscussionSeatCreateDTO(BaseModel):
    """Request DTO for adding a seat to a discussion."""
    type: str  # 'expert' or 'ai'
    expert_id: int | None = None
    ai_config_id: int | None = None
    display_name: str = Field(..., min_length=1, max_length=100)
    seat_order: int = Field(..., ge=0)


class DiscussionSeatReadDTO(BaseModel):
    """Response DTO for a discussion seat."""
    id: int
    discussion_id: int
    type: str
    expert_id: int | None = None
    ai_config_id: int | None = None
    display_name: str
    seat_order: int
    created_at: str
