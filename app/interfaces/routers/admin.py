"""Admin router — /api/admin/*

Per user-expert-auth-module-doc.md §6, §11.3:
- Expert application review (list, approve, reject)
- User management (list)
- Hidden route, no public entry — admin-only access
"""

import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.application.dtos.expert_dto import ExpertReviewDTO
from app.application.services.certification_service import CertificationService
from app.application.services.expert_service import ExpertService
from app.domain.enums.expert_status import ExpertStatus
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.auth import ForbiddenError
from app.domain.exceptions.expert import ExpertProfileNotFoundError
from app.infrastructure.db.connection import get_connection
from app.infrastructure.repositories.expert_repo import ExpertProfileRepository
from app.infrastructure.repositories.user_repo import UserRepository
from app.interfaces.middleware.auth_middleware import require_role
from app.shared.pagination import PaginationParams

router = APIRouter(prefix="/api/admin", tags=["admin"])


def get_certification_service() -> CertificationService:
    conn: sqlite3.Connection = get_connection()
    return CertificationService(conn)


def get_expert_service() -> ExpertService:
    conn: sqlite3.Connection = get_connection()
    return ExpertService(conn)


# ── Expert applications ────────────────────────────────────────

@router.get("/experts")
async def list_expert_applications(
    status: str = Query("pending", description="Filter: pending/approved/rejected"),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    _admin: dict = Depends(require_role(UserRole.ADMIN)),
):
    """List expert applications by status (admin only)."""
    conn = get_connection()
    repo = ExpertProfileRepository(conn)
    try:
        expert_status = ExpertStatus(status)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status: {status}",
        )

    pagination = PaginationParams(offset=offset, limit=limit)
    result = repo.list_by_status(expert_status, pagination)
    return result.to_dict()


@router.post("/experts/{expert_id}/approve")
async def approve_expert(
    expert_id: int,
    _admin: dict = Depends(require_role(UserRole.ADMIN)),
    service: CertificationService = Depends(get_certification_service),
):
    """Approve an expert application (admin only)."""
    try:
        return service.approve(
            expert_id=expert_id,
            reviewer_id=int(_admin["sub"]),
        )
    except ExpertProfileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )


@router.post("/experts/{expert_id}/reject")
async def reject_expert(
    expert_id: int,
    dto: ExpertReviewDTO,
    _admin: dict = Depends(require_role(UserRole.ADMIN)),
    service: CertificationService = Depends(get_certification_service),
):
    """Reject an expert application (admin only, reason >= 10 chars)."""
    if dto.action != "reject":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use action='reject' for this endpoint",
        )
    try:
        return service.reject(
            expert_id=expert_id,
            reviewer_id=int(_admin["sub"]),
            reason=dto.reason or "Insufficient qualifications for expert status",
        )
    except ExpertProfileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# ── User management ────────────────────────────────────────────

@router.get("/users")
async def list_users(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    _admin: dict = Depends(require_role(UserRole.ADMIN)),
):
    """List all users (admin only)."""
    conn = get_connection()
    repo = UserRepository(conn)
    pagination = PaginationParams(offset=offset, limit=limit)
    result = repo.list_all(pagination)
    return result.to_dict()
