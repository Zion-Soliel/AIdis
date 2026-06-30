"""Auth router — /api/auth/*

Per data-auth-alignment-fix.md §4:
- POST /api/auth/logout: revoke access_token JTI
- POST /api/auth/refresh: accepts refresh_token in body
"""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Header, status
from typing import Optional

from app.application.dtos.user_dto import (
    UserCreateDTO,
    UserLoginDTO,
    TokenRefreshDTO,
)
from app.application.services.auth_service import AuthService
from app.domain.exceptions.auth import UnauthorizedError
from app.domain.exceptions.user import UserAlreadyExistsError
from app.infrastructure.db.connection import get_connection
from app.interfaces.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


def get_auth_service() -> AuthService:
    conn: sqlite3.Connection = get_connection()
    return AuthService(conn)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    dto: UserCreateDTO,
    service: AuthService = Depends(get_auth_service),
):
    """Register a new user account. Returns access_token + refresh_token."""
    try:
        result = service.register(
            email=dto.email,
            password=dto.password,
            nickname=dto.nickname,
        )
        return result
    except UserAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": e.code, "message": e.message},
        )


@router.post("/login")
async def login(
    dto: UserLoginDTO,
    service: AuthService = Depends(get_auth_service),
):
    """Login and receive access_token + refresh_token."""
    try:
        result = service.login(email=dto.email, password=dto.password)
        return result
    except UnauthorizedError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": e.code, "message": e.message},
        )


@router.post("/refresh")
async def refresh_token(
    dto: TokenRefreshDTO,
    service: AuthService = Depends(get_auth_service),
):
    """Refresh access token using a valid refresh_token."""
    try:
        result = service.refresh_token(refresh_token=dto.refresh_token)
        return result
    except UnauthorizedError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": e.code, "message": e.message},
        )


@router.post("/logout")
async def logout(
    authorization: Optional[str] = Header(None),
    service: AuthService = Depends(get_auth_service),
):
    """Logout: revoke current access_token JTI. Returns confirmation message."""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme",
        )
    service.logout(access_token=token)
    return {"message": "Logged out successfully"}
