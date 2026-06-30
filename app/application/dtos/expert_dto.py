"""Expert DTOs — Apply, Read, Review.

Per data-auth-alignment-fix.md §3: persona fields added.
"""

from pydantic import BaseModel, Field


class ExpertApplyDTO(BaseModel):
    """Request DTO for submitting an expert application."""
    real_name: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=1, max_length=200)
    bio: str = Field(..., min_length=1, max_length=2000)
    expertise_tags: list[str] = Field(default_factory=list, max_length=20)
    avatar_url: str | None = None


class ExpertProfileReadDTO(BaseModel):
    """Response DTO for an expert profile (public)."""
    id: int
    user_id: int
    real_name: str
    title: str
    bio: str
    expertise_tags: list[str]
    avatar_url: str | None = None
    core_viewpoints: str | None = None
    debate_style: str | None = None
    signature_phrases: str | None = None
    status: str
    reviewed_by: int | None = None
    reviewed_at: str | None = None
    created_at: str
    updated_at: str


class ExpertReviewDTO(BaseModel):
    """Request DTO for admin review of an expert application."""
    action: str  # 'approve' or 'reject'
    reason: str | None = None  # Required when rejecting
