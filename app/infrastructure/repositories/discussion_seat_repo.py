"""DiscussionSeatRepository — query by discussion, ordered insertion."""

import sqlite3
from typing import Optional

from app.domain.entities.discussion_seat import DiscussionSeat
from app.domain.enums.seat_type import SeatType


class DiscussionSeatRepository:
    """Data access for DiscussionSeat (part of Discussion aggregate)."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection

    def create(self, seat: DiscussionSeat) -> DiscussionSeat:
        """Insert a new discussion seat.

        Raises:
            sqlite3.IntegrityError: If seat_order conflicts (caught by caller).
        """
        cursor = self.conn.execute(
            """INSERT INTO discussion_seats
               (discussion_id, type, expert_id, ai_config_id, display_name, seat_order)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                seat.discussion_id,
                seat.type.value,
                seat.expert_id,
                seat.ai_config_id,
                seat.display_name,
                seat.seat_order,
            ),
        )
        seat.id = cursor.lastrowid
        return seat

    def find_by_id(self, seat_id: int) -> Optional[DiscussionSeat]:
        """Find seat by primary key."""
        row = self.conn.execute(
            "SELECT * FROM discussion_seats WHERE id = ?", (seat_id,)
        ).fetchone()
        return self._to_entity(row) if row else None

    def find_by_discussion(self, discussion_id: int) -> list[DiscussionSeat]:
        """Get all seats for a discussion, ordered by seat_order."""
        rows = self.conn.execute(
            """SELECT * FROM discussion_seats
               WHERE discussion_id = ?
               ORDER BY seat_order""",
            (discussion_id,),
        ).fetchall()
        return [self._to_entity(r) for r in rows]

    def count_by_discussion(self, discussion_id: int) -> int:
        """Count seats in a discussion."""
        row = self.conn.execute(
            "SELECT COUNT(*) FROM discussion_seats WHERE discussion_id = ?",
            (discussion_id,),
        ).fetchone()
        return row[0]

    def delete(self, seat_id: int) -> None:
        """Remove a seat by ID."""
        self.conn.execute(
            "DELETE FROM discussion_seats WHERE id = ?", (seat_id,)
        )

    def is_seat_order_taken(
        self, discussion_id: int, seat_order: int, exclude_seat_id: int | None = None
    ) -> bool:
        """Check if a seat_order is already taken in a discussion."""
        query = "SELECT 1 FROM discussion_seats WHERE discussion_id = ? AND seat_order = ?"
        params: list = [discussion_id, seat_order]
        if exclude_seat_id is not None:
            query += " AND id != ?"
            params.append(exclude_seat_id)
        row = self.conn.execute(query, params).fetchone()
        return row is not None

    def _to_entity(self, row: sqlite3.Row) -> DiscussionSeat:
        return DiscussionSeat(
            id=row["id"],
            discussion_id=row["discussion_id"],
            type=SeatType(row["type"]),
            expert_id=row["expert_id"],
            ai_config_id=row["ai_config_id"],
            display_name=row["display_name"],
            seat_order=row["seat_order"],
            created_at=row["created_at"],
        )
