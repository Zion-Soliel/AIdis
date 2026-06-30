"""MessageService — send messages to a discussion, paginated retrieval."""

import sqlite3

from app.domain.entities.message import Message
from app.domain.exceptions.discussion import (
    DiscussionNotFoundError,
    DiscussionSeatNotFoundError,
)
from app.infrastructure.repositories.discussion_repo import DiscussionRepository
from app.infrastructure.repositories.discussion_seat_repo import DiscussionSeatRepository
from app.infrastructure.repositories.message_repo import MessageRepository
from app.shared.logger import get_logger
from app.shared.pagination import PaginationParams

logger = get_logger(__name__)


class MessageService:
    """Message sending and retrieval domain service."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.message_repo = MessageRepository(connection)
        self.discussion_repo = DiscussionRepository(connection)
        self.seat_repo = DiscussionSeatRepository(connection)

    def send(
        self, discussion_id: int, seat_id: int, content: str
    ) -> dict:
        """Send a message from a seat in a discussion.

        Args:
            discussion_id: Discussion ID.
            seat_id: Seat ID that is sending the message.
            content: Message content.

        Returns:
            Dict with created message.

        Raises:
            DiscussionNotFoundError: If discussion not found.
            DiscussionSeatNotFoundError: If seat not found.
        """
        discussion = self.discussion_repo.find_by_id(discussion_id)
        if not discussion:
            raise DiscussionNotFoundError(discussion_id)

        seat = self.seat_repo.find_by_id(seat_id)
        if not seat or seat.discussion_id != discussion_id:
            raise DiscussionSeatNotFoundError(seat_id)

        turn_order = self.message_repo.get_next_turn_order(discussion_id)

        message = Message(
            id=None,
            discussion_id=discussion_id,
            seat_id=seat_id,
            content=content,
            turn_order=turn_order,
        )
        self.message_repo.create(message)
        self.conn.commit()

        logger.info(
            f"Message sent: discussion_id={discussion_id} "
            f"seat_id={seat_id} turn={turn_order}"
        )
        return {
            "id": message.id,
            "discussion_id": message.discussion_id,
            "seat_id": message.seat_id,
            "content": message.content,
            "turn_order": message.turn_order,
            "created_at": message.created_at,
        }

    def list_messages(
        self,
        discussion_id: int,
        offset: int = 0,
        limit: int = 50,
    ) -> dict:
        """Get paginated messages for a discussion, ordered by turn_order.

        Args:
            discussion_id: Discussion ID.
            offset: Pagination offset.
            limit: Page size.

        Returns:
            Paginated dict with messages.
        """
        pagination = PaginationParams(offset=offset, limit=limit)
        result = self.message_repo.list_by_discussion(discussion_id, pagination)
        return result.to_dict()
