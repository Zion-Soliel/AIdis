"""Analysis router — /api/discussions/{id}/analysis and /summary"""

import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.application.services.analysis_service import AnalysisService
from app.domain.exceptions.analysis import SummaryNotFoundError
from app.domain.exceptions.discussion import DiscussionNotFoundError
from app.infrastructure.db.connection import get_connection

router = APIRouter(prefix="/api/discussions", tags=["analysis"])


def get_analysis_service() -> AnalysisService:
    conn: sqlite3.Connection = get_connection()
    return AnalysisService(conn)


@router.get("/{discussion_id}/analysis")
async def get_analysis_events(
    discussion_id: int,
    event_type: Optional[str] = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    service: AnalysisService = Depends(get_analysis_service),
):
    """Get analysis events for a discussion."""
    try:
        return service.get_events(
            discussion_id=discussion_id,
            event_type=event_type,
            offset=offset,
            limit=limit,
        )
    except DiscussionNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )


@router.get("/{discussion_id}/summary")
async def get_discussion_summary(
    discussion_id: int,
    service: AnalysisService = Depends(get_analysis_service),
):
    """Get the discussion summary."""
    try:
        return service.get_summary(discussion_id=discussion_id)
    except DiscussionNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
    except SummaryNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": e.code, "message": e.message},
        )
