"""MessageRepository — paginated query by discussion, append with auto turn_order."""

import sqlite3
from typing import Optional

from app.domain.entities.message import Message
from app.shared.pagination import PaginatedResult, PaginationParams


class MessageRepository:
    """Data access for Message (part of Discussion aggregate)."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection

    def create(self, message: Message) -> Message:
        """Insert a new message. turn_order should be set before calling
        (use get_next_turn_order)."""
        cursor = self.conn.execute(
            """INSERT INTO messages (discussion_id, seat_id, content, turn_order)
               VALUES (?, ?, ?, ?)""",
            (
                message.discussion_id,
                message.seat_id,
                message.content,
                message.turn_order,
            ),
        )
        message.id = cursor.lastrowid
        return message

    def find_by_id(self, message_id: int) -> Optional[Message]:
        """Find message by primary key."""
        row = self.conn.execute(
            "SELECT * FROM messages WHERE id = ?", (message_id,)
        ).fetchone()
        return self._to_entity(row) if row else None

    def get_next_turn_order(self, discussion_id: int) -> int:
        """Get the next turn_order for a discussion (auto-increment)."""
        row = self.conn.execute(
            """SELECT COALESCE(MAX(turn_order), 0) + 1
               FROM messages WHERE discussion_id = ?""",
            (discussion_id,),
        ).fetchone()
        return row[0]

    def list_by_discussion(
        self,
        discussion_id: int,
        pagination: PaginationParams,
    ) -> PaginatedResult:
        """Paginated messages for a discussion, ordered by turn_order."""
        total = self.conn.execute(
            "SELECT COUNT(*) FROM messages WHERE discussion_id = ?",
            (discussion_id,),
        ).fetchone()[0]

        rows = self.conn.execute(
            f"""SELECT * FROM messages
                WHERE discussion_id = ?
                ORDER BY turn_order
                {pagination.sql_clause}""",
            (discussion_id, *pagination.sql_params),
        ).fetchall()

        return PaginatedResult(
            items=[self._row_to_dict(r) for r in rows],
            total=total,
            offset=pagination.offset,
            limit=pagination.limit,
        )

    def delete(self, message_id: int) -> None:
        """Delete a message by ID."""
        self.conn.execute(
            "DELETE FROM messages WHERE id = ?", (message_id,)
        )

    def _to_entity(self, row: sqlite3.Row) -> Message:
        return Message(
            id=row["id"],
            discussion_id=row["discussion_id"],
            seat_id=row["seat_id"],
            content=row["content"],
            turn_order=row["turn_order"],
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "discussion_id": row["discussion_id"],
            "seat_id": row["seat_id"],
            "content": row["content"],
            "turn_order": row["turn_order"],
            "created_at": row["created_at"],
        }
