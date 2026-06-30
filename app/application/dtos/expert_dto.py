"""Expert DTOs — Apply, Read, Review, Persona, Match.

Per user-expert-auth-module-doc.md §4, §10.
"""

from pydantic import BaseModel, Field


class ExpertApplyDTO(BaseModel):
    """Request DTO for submitting an expert application."""
    real_name: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=1, max_length=200)
    bio: str = Field(..., min_length=1, max_length=2000)
    expertise_tags: list[str] = Field(default_factory=list, max_length=20)
    avatar_url: str | None = None


class ExpertPersonaDTO(BaseModel):
    """Request DTO for supplementing AI persona fields."""
    core_viewpoints: str | None = None
    debate_style: str | None = None
    signature_phrases: str | None = None


class ExpertReapplyDTO(BaseModel):
    """Request DTO for reapplying after cooldown."""
    real_name: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=1, max_length=200)
    bio: str = Field(..., min_length=1, max_length=2000)
    expertise_tags: list[str] = Field(default_factory=list, max_length=20)
    avatar_url: str | None = None


class ExpertProfileReadDTO(BaseModel):
    """Response DTO for an expert profile."""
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
    rejection_reason: str | None = None
    rejected_at: str | None = None
    created_at: str
    updated_at: str


class ExpertPublicDTO(BaseModel):
    """Response DTO for public expert listing with match_score."""
    id: int
    real_name: str
    title: str
    bio: str
    avatar_url: str | None = None
    expertise_tags: list[str]
    match_score: int = 0


class ExpertReviewDTO(BaseModel):
    """Request DTO for admin review of an expert application."""
    action: str  # 'approve' or 'reject'
    reason: str | None = None  # Required when rejecting (≥10 chars)
