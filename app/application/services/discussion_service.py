"""DiscussionService — create, list, update, delete, seat management."""

import sqlite3
from typing import Optional

from app.domain.entities.discussion import Discussion
from app.domain.entities.discussion_seat import DiscussionSeat
from app.domain.enums.discussion_status import DiscussionStatus
from app.domain.enums.discussion_visibility import DiscussionVisibility
from app.domain.enums.seat_type import SeatType
from app.domain.exceptions.auth import ForbiddenError
from app.domain.exceptions.discussion import (
    DiscussionNotFoundError,
    DiscussionSeatConflictError,
    DiscussionSeatNotFoundError,
)
from app.infrastructure.repositories.discussion_repo import DiscussionRepository
from app.infrastructure.repositories.discussion_seat_repo import DiscussionSeatRepository
from app.shared.logger import get_logger
from app.shared.pagination import PaginationParams

logger = get_logger(__name__)


class DiscussionService:
    """Discussion management domain service."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.discussion_repo = DiscussionRepository(connection)
        self.seat_repo = DiscussionSeatRepository(connection)

    def create(
        self,
        user_id: int,
        title: str,
        topic: str,
        description: str = "",
        max_seats: int = 6,
        visibility: str = "public",
    ) -> dict:
        """Create a new discussion.

        Args:
            user_id: Creator user ID.
            title: Discussion title.
            topic: Discussion topic.
            description: Optional description.
            max_seats: Maximum number of seats.
            visibility: 'public' or 'private'.

        Returns:
            Dict with created discussion.
        """
        discussion = Discussion(
            id=None,
            title=title,
            description=description,
            topic=topic,
            status=DiscussionStatus.DRAFT,
            max_seats=max_seats,
            visibility=DiscussionVisibility(visibility),
            created_by=user_id,
        )
        self.discussion_repo.create(discussion)
        self.conn.commit()

        logger.info(
            f"Discussion created: id={discussion.id} title={title} by user_id={user_id}"
        )
        return self._discussion_to_dict(discussion)

    def get_detail(self, discussion_id: int) -> dict:
        """Get discussion detail with seats.

        Args:
            discussion_id: Discussion ID.

        Returns:
            Dict with discussion and seats.

        Raises:
            DiscussionNotFoundError: If not found.
        """
        discussion = self.discussion_repo.find_by_id(discussion_id)
        if not discussion:
            raise DiscussionNotFoundError(discussion_id)

        seats = self.seat_repo.find_by_discussion(discussion_id)
        result = self._discussion_to_dict(discussion)
        result["seats"] = [self._seat_to_dict(s) for s in seats]
        return result

    def list_discussions(
        self,
        status: Optional[str] = None,
        visibility: Optional[str] = None,
        created_by: Optional[int] = None,
        offset: int = 0,
        limit: int = 20,
    ) -> dict:
        """List discussions with filters and pagination.

        Args:
            status: Optional status filter.
            visibility: Optional visibility filter.
            created_by: Optional creator filter.
            offset: Pagination offset.
            limit: Page size.

        Returns:
            Paginated dict with discussions.
        """
        pagination = PaginationParams(offset=offset, limit=limit)
        result = self.discussion_repo.list_discussions(
            status=DiscussionStatus(status) if status else None,
            visibility=DiscussionVisibility(visibility) if visibility else None,
            created_by=created_by,
            pagination=pagination,
        )
        return result.to_dict()

    def update(
        self,
        discussion_id: int,
        user_id: int,
        is_admin: bool,
        title: Optional[str] = None,
        description: Optional[str] = None,
        topic: Optional[str] = None,
        max_seats: Optional[int] = None,
        visibility: Optional[str] = None,
        status: Optional[str] = None,
    ) -> dict:
        """Update discussion metadata.

        Args:
            discussion_id: Discussion ID.
            user_id: Requesting user ID.
            is_admin: Whether user is admin.
            title: New title.
            description: New description.
            topic: New topic.
            max_seats: New max seats.
            visibility: New visibility.
            status: New status (state machine transition).

        Returns:
            Dict with updated discussion.

        Raises:
            DiscussionNotFoundError: If not found.
            ForbiddenError: If user is not creator or admin.
        """
        discussion = self.discussion_repo.find_by_id(discussion_id)
        if not discussion:
            raise DiscussionNotFoundError(discussion_id)

        if discussion.created_by != user_id and not is_admin:
            raise ForbiddenError("Only creator or admin can update discussion")

        if title is not None:
            discussion.title = title
        if description is not None:
            discussion.description = description
        if topic is not None:
            discussion.topic = topic
        if max_seats is not None:
            discussion.max_seats = max_seats
        if visibility is not None:
            discussion.visibility = DiscussionVisibility(visibility)
        if status is not None:
            discussion.transition_to(DiscussionStatus(status))

        self.discussion_repo.update(discussion)
        self.conn.commit()

        logger.info(f"Discussion updated: id={discussion_id}")
        return self._discussion_to_dict(discussion)

    def delete(
        self, discussion_id: int, user_id: int, is_admin: bool
    ) -> None:
        """Delete a discussion (cascade).

        Args:
            discussion_id: Discussion ID.
            user_id: Requesting user ID.
            is_admin: Whether user is admin.

        Raises:
            DiscussionNotFoundError: If not found.
            ForbiddenError: If user is not creator or admin.
        """
        discussion = self.discussion_repo.find_by_id(discussion_id)
        if not discussion:
            raise DiscussionNotFoundError(discussion_id)

        if discussion.created_by != user_id and not is_admin:
            raise ForbiddenError("Only creator or admin can delete discussion")

        self.discussion_repo.delete(discussion_id)
        self.conn.commit()

        logger.info(f"Discussion deleted: id={discussion_id}")

    # ── Seat management ──────────────────────────────────────────

    def add_seat(
        self,
        discussion_id: int,
        user_id: int,
        is_admin: bool,
        seat_type: str,
        display_name: str,
        seat_order: int,
        expert_id: Optional[int] = None,
        ai_config_id: Optional[int] = None,
    ) -> dict:
        """Add a seat (expert or AI) to a discussion.

        Args:
            discussion_id: Discussion ID.
            user_id: Requesting user ID.
            is_admin: Whether user is admin.
            seat_type: 'expert' or 'ai'.
            display_name: Display name for the seat.
            seat_order: Order in the discussion.
            expert_id: Expert profile ID (for expert seats).
            ai_config_id: AI config ID (for AI seats).

        Returns:
            Dict with created seat.

        Raises:
            DiscussionNotFoundError: If discussion not found.
            ForbiddenError: If not creator/admin.
            DiscussionSeatConflictError: If seat_order taken.
        """
        discussion = self.discussion_repo.find_by_id(discussion_id)
        if not discussion:
            raise DiscussionNotFoundError(discussion_id)

        if discussion.created_by != user_id and not is_admin:
            raise ForbiddenError("Only creator or admin can manage seats")

        if self.seat_repo.is_seat_order_taken(discussion_id, seat_order):
            raise DiscussionSeatConflictError(discussion_id, seat_order)

        seat = DiscussionSeat(
            id=None,
            discussion_id=discussion_id,
            type=SeatType(seat_type),
            expert_id=expert_id,
            ai_config_id=ai_config_id,
            display_name=display_name,
            seat_order=seat_order,
        )
        self.seat_repo.create(seat)
        self.conn.commit()

        logger.info(
            f"Seat added: discussion_id={discussion_id} "
            f"type={seat_type} order={seat_order}"
        )
        return self._seat_to_dict(seat)

    def remove_seat(
        self,
        discussion_id: int,
        seat_id: int,
        user_id: int,
        is_admin: bool,
    ) -> None:
        """Remove a seat from a discussion.

        Args:
            discussion_id: Discussion ID.
            seat_id: Seat ID to remove.
            user_id: Requesting user ID.
            is_admin: Whether user is admin.

        Raises:
            DiscussionNotFoundError: If discussion not found.
            DiscussionSeatNotFoundError: If seat not found.
            ForbiddenError: If not creator/admin.
        """
        discussion = self.discussion_repo.find_by_id(discussion_id)
        if not discussion:
            raise DiscussionNotFoundError(discussion_id)

        if discussion.created_by != user_id and not is_admin:
            raise ForbiddenError("Only creator or admin can manage seats")

        seat = self.seat_repo.find_by_id(seat_id)
        if not seat or seat.discussion_id != discussion_id:
            raise DiscussionSeatNotFoundError(seat_id)

        self.seat_repo.delete(seat_id)
        self.conn.commit()

        logger.info(f"Seat removed: id={seat_id} discussion_id={discussion_id}")

    def _discussion_to_dict(self, d: Discussion) -> dict:
        return {
            "id": d.id,
            "title": d.title,
            "description": d.description,
            "topic": d.topic,
            "status": d.status.value,
            "max_seats": d.max_seats,
            "visibility": d.visibility.value,
            "created_by": d.created_by,
            "created_at": d.created_at,
            "updated_at": d.updated_at,
        }

    def _seat_to_dict(self, s: DiscussionSeat) -> dict:
        return {
            "id": s.id,
            "discussion_id": s.discussion_id,
            "type": s.type.value,
            "expert_id": s.expert_id,
            "ai_config_id": s.ai_config_id,
            "display_name": s.display_name,
            "seat_order": s.seat_order,
            "created_at": s.created_at,
        }
