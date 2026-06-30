"""Messages router — /api/discussions/{id}/messages/*"""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.application.dtos.message_dto import MessageCreateDTO
from app.application.services.message_service import MessageService
from app.domain.exceptions.discussion import (
    DiscussionNotFoundError,
    DiscussionSeatNotFoundError,
)
from app.infrastructure.db.connection import get_connection
from app.interfaces.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/discussions", tags=["messages"])


def get_message_service() -> MessageService:
    conn: sqlite3.Connection = get_connection()
    return MessageService(conn)


@router.post("/{discussion_id}/messages", status_code=status.HTTP_201_CREATED)
async def send_message(
    discussion_id: int,
    dto: MessageCreateDTO,
    seat_id: int = Query(..., description="Seat ID sending the message"),
    payload: dict = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
):
    """Send a message in a discussion from a specified seat."""
    try:
        return service.send(
            discussion_id=discussion_id,
            seat_id=seat_id,
            content=dto.content,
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


@router.get("/{discussion_id}/messages")
async def list_messages(
    discussion_id: int,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    service: MessageService = Depends(get_message_service),
):
    """Get paginated messages for a discussion."""
    return service.list_messages(
        discussion_id=discussion_id,
        offset=offset,
        limit=limit,
    )
