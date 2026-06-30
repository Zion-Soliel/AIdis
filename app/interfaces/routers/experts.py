"""Experts router — /api/experts/*

Per user-expert-auth-module-doc.md §10, §11.2:
- Expert matching with tags + exclude_discussion_ids
- Persona supplement (PUT /api/experts/me/persona)
- Reapply (POST /api/experts/reapply)
"""

import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.application.dtos.expert_dto import (
    ExpertApplyDTO,
    ExpertPersonaDTO,
    ExpertReapplyDTO,
    ExpertReviewDTO,
)
from app.application.services.certification_service import CertificationService
from app.application.services.expert_service import ExpertService
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.auth import ForbiddenError
from app.domain.exceptions.expert import (
    ExpertAlreadyExistsError,
    ExpertProfileNotFoundError,
)
from app.infrastructure.db.connection import get_connection
from app.infrastructure.repositories.expert_repo import ExpertProfileRepository
from app.interfaces.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/experts", tags=["experts"])


def get_expert_service() -> ExpertService:
    conn: sqlite3.Connection = get_connection()
    return ExpertService(conn)


def get_certification_service() -> CertificationService:
    conn: sqlite3.Connection = get_connection()
    return CertificationService(conn)


# ── Apply ──────────────────────────────────────────────────────

@router.post("/apply", status_code=status.HTTP_201_CREATED)
async def apply_for_expert(
    dto: ExpertApplyDTO,
    payload: dict = Depends(get_current_user),
    service: CertificationService = Depends(get_certification_service),
):
    """Submit an expert certification application (§5 state machine)."""
    try:
        result = service.submit(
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
    except ForbiddenError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": e.code, "message": e.message},
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# ── Reapply (after cooldown) ───────────────────────────────────

@router.post("/reapply", status_code=status.HTTP_200_OK)
async def reapply_for_expert(
    dto: ExpertReapplyDTO,
    payload: dict = Depends(get_current_user),
    service: CertificationService = Depends(get_certification_service),
):
    """Reapply after cooldown period expires (§5)."""
    try:
        result = service.reapply(
            user_id=int(payload["sub"]),
            real_name=dto.real_name,
            title=dto.title,
            bio=dto.bio,
            expertise_tags=dto.expertise_tags,
            avatar_url=dto.avatar_url,
        )
        return result
    except ExpertProfileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
    except ForbiddenError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": e.code, "message": e.message},
        )


# ── My profile ─────────────────────────────────────────────────

@router.get("/me")
async def get_my_profile(
    payload: dict = Depends(get_current_user),
    service: ExpertService = Depends(get_expert_service),
):
    """Get the current user's expert profile (any status)."""
    try:
        return service.get_my_profile(user_id=int(payload["sub"]))
    except ExpertProfileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )


# ── Persona supplement ─────────────────────────────────────────

@router.put("/me/persona")
async def supplement_persona(
    dto: ExpertPersonaDTO,
    payload: dict = Depends(get_current_user),
    service: CertificationService = Depends(get_certification_service),
):
    """Supplement AI persona fields (approved experts only, §4.2)."""
    try:
        return service.supplement_persona(
            user_id=int(payload["sub"]),
            core_viewpoints=dto.core_viewpoints,
            debate_style=dto.debate_style,
            signature_phrases=dto.signature_phrases,
        )
    except ExpertProfileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
    except ForbiddenError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": e.code, "message": e.message},
        )


# ── Public profile ─────────────────────────────────────────────

@router.get("/{expert_id}")
async def get_expert_profile(
    expert_id: int,
    service: ExpertService = Depends(get_expert_service),
):
    """Get a public expert profile by ID (approved only)."""
    try:
        return service.get_public_profile(expert_id=expert_id)
    except ExpertProfileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )


# ── Expert matching (list with tags/exclusion) ─────────────────

@router.get("")
async def list_experts(
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    limit: int = Query(10, ge=1, le=20),
    offset: int = Query(0, ge=0),
    exclude_discussion_ids: Optional[str] = Query(
        None, description="Comma-separated discussion IDs to exclude seated experts"
    ),
    service: ExpertService = Depends(get_expert_service),
):
    """List approved experts with optional tag matching and seat exclusion (§10).

    Returns experts sorted by match_score DESC, then id ASC.
    """
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None
    exclude_ids = None
    if exclude_discussion_ids:
        exclude_ids = [
            int(x.strip())
            for x in exclude_discussion_ids.split(",")
            if x.strip().isdigit()
        ]

    conn = get_connection()
    repo = ExpertProfileRepository(conn)
    result = repo.find_approved_by_tags(
        tags=tag_list,
        limit=limit,
        offset=offset,
        exclude_discussion_ids=exclude_ids,
    )
    return result.to_dict()
