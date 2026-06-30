"""Experts router — /api/experts/*"""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.application.dtos.expert_dto import ExpertApplyDTO
from app.application.services.expert_service import ExpertService
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.auth import ForbiddenError
from app.domain.exceptions.expert import (
    ExpertAlreadyExistsError,
    ExpertProfileNotFoundError,
)
from app.infrastructure.db.connection import get_connection
from app.interfaces.middleware.auth_middleware import get_current_user, require_role

router = APIRouter(prefix="/api/experts", tags=["experts"])


def get_expert_service() -> ExpertService:
    conn: sqlite3.Connection = get_connection()
    return ExpertService(conn)


@router.post("/apply", status_code=status.HTTP_201_CREATED)
async def apply_for_expert(
    dto: ExpertApplyDTO,
    payload: dict = Depends(get_current_user),
    service: ExpertService = Depends(get_expert_service),
):
    """Submit an expert certification application."""
    try:
        result = service.apply(
            user_id=int(payload["sub"]),
            real_name=dto.real_name,
            title=dto.title,
            bio=dto.bio,
            expertise_tags=dto.expertise_tags,
            avatar_url=dto.avatar_url,
        )
        return result
    except ExpertAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": e.code, "message": e.message},
        )


@router.get("/me")
async def get_my_profile(
    payload: dict = Depends(get_current_user),
    service: ExpertService = Depends(get_expert_service),
):
    """Get the current user's expert profile."""
    try:
        return service.get_my_profile(user_id=int(payload["sub"]))
    except ExpertProfileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )


@router.get("/{expert_id}")
async def get_expert_profile(
    expert_id: int,
    service: ExpertService = Depends(get_expert_service),
):
    """Get a public expert profile by ID."""
    try:
        return service.get_public_profile(expert_id=expert_id)
    except ExpertProfileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )


@router.get("")
async def list_experts(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    service: ExpertService = Depends(get_expert_service),
):
    """List approved expert profiles (public)."""
    return service.list_approved(offset=offset, limit=limit)
