"""User DTOs — Create, Read, Update.

Per data-auth-alignment-fix.md §2: nickname added to registration.
"""

from pydantic import BaseModel, EmailStr, Field


class UserCreateDTO(BaseModel):
    """Request DTO for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    nickname: str = Field(default="", max_length=100)


class UserLoginDTO(BaseModel):
    """Request DTO for user login."""
    email: EmailStr
    password: str


class TokenRefreshDTO(BaseModel):
    """Request DTO for token refresh."""
    refresh_token: str


class UserReadDTO(BaseModel):
    """Response DTO for user (hides hashed_password)."""
    id: int
    email: str
    nickname: str
    avatar_url: str | None = None
    role: str
    status: str
    created_at: str


class UserUpdateDTO(BaseModel):
    """Request DTO for partial user update."""
    email: EmailStr | None = None
    password: str | None = Field(None, min_length=8, max_length=128)
    nickname: str | None = Field(None, max_length=100)
    avatar_url: str | None = None


class TokenResponseDTO(BaseModel):
    """Response DTO with JWT token pair."""
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
