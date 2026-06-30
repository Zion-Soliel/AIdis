"""AnalysisEventRepository — query by discussion, batch create."""

import json
import sqlite3
from typing import Optional

from app.domain.entities.analysis_event import AnalysisEvent
from app.domain.enums.analysis_event_type import AnalysisEventType
from app.shared.pagination import PaginatedResult, PaginationParams


class AnalysisEventRepository:
    """Data access for AnalysisEvent (part of Discussion aggregate)."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection

    def create(self, event: AnalysisEvent) -> AnalysisEvent:
        """Insert a single analysis event."""
        cursor = self.conn.execute(
            """INSERT INTO analysis_events
               (discussion_id, message_id, type, severity, summary, related_seat_ids)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                event.discussion_id,
                event.message_id,
                event.type.value,
                event.severity,
                event.summary,
                json.dumps(event.related_seat_ids),
            ),
        )
        event.id = cursor.lastrowid
        return event

    def create_batch(self, events: list[AnalysisEvent]) -> list[AnalysisEvent]:
        """Batch insert analysis events in a single transaction."""
        for event in events:
            self.create(event)
        return events

    def find_by_id(self, event_id: int) -> Optional[AnalysisEvent]:
        """Find analysis event by primary key."""
        row = self.conn.execute(
            "SELECT * FROM analysis_events WHERE id = ?", (event_id,)
        ).fetchone()
        return self._to_entity(row) if row else None

    def list_by_discussion(
        self,
        discussion_id: int,
        event_type: Optional[AnalysisEventType] = None,
        pagination: PaginationParams | None = None,
    ) -> PaginatedResult:
        """List analysis events for a discussion, optionally filtered by type."""
        if pagination is None:
            pagination = PaginationParams()

        conditions = ["discussion_id = ?"]
        params: list = [discussion_id]

        if event_type:
            conditions.append("type = ?")
            params.append(event_type.value)

        where_clause = "WHERE " + " AND ".join(conditions)

        total = self.conn.execute(
            f"SELECT COUNT(*) FROM analysis_events {where_clause}", params
        ).fetchone()[0]

        rows = self.conn.execute(
            f"""SELECT * FROM analysis_events {where_clause}
                ORDER BY created_at
                {pagination.sql_clause}""",
            params + list(pagination.sql_params),
        ).fetchall()

        return PaginatedResult(
            items=[self._row_to_dict(r) for r in rows],
            total=total,
            offset=pagination.offset,
            limit=pagination.limit,
        )

    def _to_entity(self, row: sqlite3.Row) -> AnalysisEvent:
        return AnalysisEvent(
            id=row["id"],
            discussion_id=row["discussion_id"],
            message_id=row["message_id"],
            type=AnalysisEventType(row["type"]),
            severity=row["severity"],
            summary=row["summary"],
            related_seat_ids=json.loads(row["related_seat_ids"]),
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "discussion_id": row["discussion_id"],
            "message_id": row["message_id"],
            "type": row["type"],
            "severity": row["severity"],
            "summary": row["summary"],
            "related_seat_ids": json.loads(row["related_seat_ids"]),
            "created_at": row["created_at"],
        }
