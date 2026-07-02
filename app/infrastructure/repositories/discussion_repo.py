"""DiscussionRepository — CRUD, query by creator/status/visibility."""

import sqlite3
from typing import Optional

from app.domain.entities.discussion import Discussion
from app.domain.enums.discussion_status import DiscussionStatus
from app.domain.enums.discussion_visibility import DiscussionVisibility
from app.shared.pagination import PaginatedResult, PaginationParams


class DiscussionRepository:
    """Data access for Discussion aggregate root."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection

    def create(self, discussion: Discussion) -> Discussion:
        """Insert a new discussion."""
        cursor = self.conn.execute(
            """INSERT INTO discussions
               (title, description, topic, status, max_seats, visibility, created_by)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                discussion.title,
                discussion.description,
                discussion.topic,
                discussion.status.value,
                discussion.max_seats,
                discussion.visibility.value,
                discussion.created_by,
            ),
        )
        discussion.id = cursor.lastrowid
        return discussion

    def find_by_id(self, discussion_id: int) -> Optional[Discussion]:
        """Find discussion by primary key."""
        row = self.conn.execute(
            "SELECT * FROM discussions WHERE id = ?", (discussion_id,)
        ).fetchone()
        return self._to_entity(row) if row else None

    def update(self, discussion: Discussion) -> Discussion:
        """Update discussion fields."""
        self.conn.execute(
            """UPDATE discussions
               SET title=?, description=?, topic=?, status=?, max_seats=?,
                   visibility=?, updated_at=datetime('now')
               WHERE id=?""",
            (
                discussion.title,
                discussion.description,
                discussion.topic,
                discussion.status.value,
                discussion.max_seats,
                discussion.visibility.value,
                discussion.id,
            ),
        )
        return discussion

    def delete(self, discussion_id: int) -> None:
        """Delete discussion by ID (cascades to seats, messages, etc.)."""
        self.conn.execute(
            "DELETE FROM discussions WHERE id = ?", (discussion_id,)
        )

    def list_discussions(
        self,
        status: Optional[DiscussionStatus] = None,
        visibility: Optional[DiscussionVisibility] = None,
        created_by: Optional[int] = None,
        pagination: PaginationParams | None = None,
    ) -> PaginatedResult:
        """List discussions with optional filters."""
        if pagination is None:
            pagination = PaginationParams()

        conditions = []
        params: list = []

        if status:
            conditions.append("status = ?")
            params.append(status.value)
        if visibility:
            conditions.append("visibility = ?")
            params.append(visibility.value)
        if created_by:
            conditions.append("created_by = ?")
            params.append(created_by)

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        total = self.conn.execute(
            f"SELECT COUNT(*) FROM discussions {where_clause}", params
        ).fetchone()[0]

        rows = self.conn.execute(
            f"""SELECT * FROM discussions {where_clause}
                ORDER BY created_at DESC
                {pagination.sql_clause}""",
            params + list(pagination.sql_params),
        ).fetchall()

        return PaginatedResult(
            items=[self._row_to_dict(r) for r in rows],
            total=total,
            offset=pagination.offset,
            limit=pagination.limit,
        )

    def _to_entity(self, row: sqlite3.Row) -> Discussion:
        return Discussion(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            topic=row["topic"],
            status=DiscussionStatus(row["status"]),
            max_seats=row["max_seats"],
            visibility=DiscussionVisibility(row["visibility"]),
            created_by=row["created_by"],
            started_at=row["started_at"] if "started_at" in row.keys() else None,
            ended_at=row["ended_at"] if "ended_at" in row.keys() else None,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "title": row["title"],
            "description": row["description"],
            "topic": row["topic"],
            "status": row["status"],
            "max_seats": row["max_seats"],
            "visibility": row["visibility"],
            "created_by": row["created_by"],
            "started_at": row["started_at"] if "started_at" in row.keys() else None,
            "ended_at": row["ended_at"] if "ended_at" in row.keys() else None,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
