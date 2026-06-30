"""Discussions router — /api/discussions/*"""

import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.application.dtos.discussion_dto import (
    DiscussionCreateDTO,
    DiscussionSeatCreateDTO,
    DiscussionUpdateDTO,
)
from app.application.services.discussion_service import DiscussionService
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.auth import ForbiddenError
from app.domain.exceptions.discussion import (
    DiscussionNotFoundError,
    DiscussionSeatConflictError,
    DiscussionSeatNotFoundError,
    DiscussionStatusTransitionError,
)
from app.infrastructure.db.connection import get_connection
from app.interfaces.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/discussions", tags=["discussions"])


def get_discussion_service() -> DiscussionService:
    conn: sqlite3.Connection = get_connection()
    return DiscussionService(conn)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_discussion(
    dto: DiscussionCreateDTO,
    payload: dict = Depends(get_current_user),
    service: DiscussionService = Depends(get_discussion_service),
):
    """Create a new discussion."""
    return service.create(
        user_id=int(payload["sub"]),
        title=dto.title,
        topic=dto.topic,
        description=dto.description,
        max_seats=dto.max_seats,
        visibility=dto.visibility,
    )


@router.get("")
async def list_discussions(
    status: Optional[str] = Query(None),
    visibility: Optional[str] = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    service: DiscussionService = Depends(get_discussion_service),
):
    """List discussions with optional filters."""
    return service.list_discussions(
        status=status,
        visibility=visibility,
        offset=offset,
        limit=limit,
    )


@router.get("/{discussion_id}")
async def get_discussion(
    discussion_id: int,
    service: DiscussionService = Depends(get_discussion_service),
):
    """Get discussion detail with seats."""
    try:
        return service.get_detail(discussion_id)
    except DiscussionNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )


@router.put("/{discussion_id}")
async def update_discussion(
    discussion_id: int,
    dto: DiscussionUpdateDTO,
    payload: dict = Depends(get_current_user),
    service: DiscussionService = Depends(get_discussion_service),
):
    """Update discussion metadata and/or transition status."""
    is_admin = UserRole(payload["role"]) == UserRole.ADMIN
    try:
        return service.update(
            discussion_id=discussion_id,
            user_id=int(payload["sub"]),
            is_admin=is_admin,
            title=dto.title,
            description=dto.description,
            topic=dto.topic,
            max_seats=dto.max_seats,
            visibility=dto.visibility,
            status=dto.status,
        )
    except DiscussionNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
    except ForbiddenError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": e.code, "message": e.message},
        )
    except DiscussionStatusTransitionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": e.code, "message": e.message},
        )


@router.delete("/{discussion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_discussion(
    discussion_id: int,
    payload: dict = Depends(get_current_user),
    service: DiscussionService = Depends(get_discussion_service),
):
    """Delete a discussion (creator or admin)."""
    is_admin = UserRole(payload["role"]) == UserRole.ADMIN
    try:
        service.delete(
            discussion_id=discussion_id,
            user_id=int(payload["sub"]),
            is_admin=is_admin,
        )
    except DiscussionNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
    except ForbiddenError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": e.code, "message": e.message},
        )


# ── Seats sub-resource ──────────────────────────────────────────

@router.post("/{discussion_id}/seats", status_code=status.HTTP_201_CREATED)
async def add_seat(
    discussion_id: int,
    dto: DiscussionSeatCreateDTO,
    payload: dict = Depends(get_current_user),
    service: DiscussionService = Depends(get_discussion_service),
):
    """Add a seat (expert or AI) to a discussion."""
    is_admin = UserRole(payload["role"]) == UserRole.ADMIN
    try:
        return service.add_seat(
            discussion_id=discussion_id,
            user_id=int(payload["sub"]),
            is_admin=is_admin,
            seat_type=dto.type,
            display_name=dto.display_name,
            seat_order=dto.seat_order,
            expert_id=dto.expert_id,
            ai_config_id=dto.ai_config_id,
        )
    except DiscussionNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
    except ForbiddenError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": e.code, "message": e.message},
        )
    except DiscussionSeatConflictError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": e.code, "message": e.message},
        )


@router.delete(
    "/{discussion_id}/seats/{seat_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_seat(
    discussion_id: int,
    seat_id: int,
    payload: dict = Depends(get_current_user),
    service: DiscussionService = Depends(get_discussion_service),
):
    """Remove a seat from a discussion."""
    is_admin = UserRole(payload["role"]) == UserRole.ADMIN
    try:
        service.remove_seat(
            discussion_id=discussion_id,
            seat_id=seat_id,
            user_id=int(payload["sub"]),
            is_admin=is_admin,
        )
    except DiscussionNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
    except DiscussionSeatNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
    except ForbiddenError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": e.code, "message": e.message},
        )
