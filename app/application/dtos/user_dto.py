"""User DTOs — Create, Read, Update."""

from pydantic import BaseModel, EmailStr, Field


class UserCreateDTO(BaseModel):
    """Request DTO for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class UserLoginDTO(BaseModel):
    """Request DTO for user login."""
    email: EmailStr
    password: str


class UserReadDTO(BaseModel):
    """Response DTO for user (hides hashed_password)."""
    id: int
    email: str
    role: str
    created_at: str


class UserUpdateDTO(BaseModel):
    """Request DTO for partial user update."""
    email: EmailStr | None = None
    password: str | None = Field(None, min_length=8, max_length=128)


class TokenResponseDTO(BaseModel):
    """Response DTO with JWT token pair."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
