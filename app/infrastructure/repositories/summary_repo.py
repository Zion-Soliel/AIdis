"""DiscussionSummaryRepository — one-to-one with Discussion."""

import json
import sqlite3
from typing import Optional

from app.domain.entities.discussion_summary import DiscussionSummary
from app.domain.enums.sentiment import Sentiment


class DiscussionSummaryRepository:
    """Data access for DiscussionSummary (one-to-one with Discussion)."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection

    def create(self, summary: DiscussionSummary) -> DiscussionSummary:
        """Insert a new discussion summary."""
        cursor = self.conn.execute(
            """INSERT INTO discussion_summaries
               (discussion_id, key_agreements, key_disagreements,
                overall_sentiment, highlights)
               VALUES (?, ?, ?, ?, ?)""",
            (
                summary.discussion_id,
                json.dumps(summary.key_agreements, ensure_ascii=False),
                json.dumps(summary.key_disagreements, ensure_ascii=False),
                summary.overall_sentiment.value,
                json.dumps(summary.highlights, ensure_ascii=False),
            ),
        )
        summary.id = cursor.lastrowid
        return summary

    def find_by_discussion_id(
        self, discussion_id: int
    ) -> Optional[DiscussionSummary]:
        """Find summary by discussion_id (unique)."""
        row = self.conn.execute(
            "SELECT * FROM discussion_summaries WHERE discussion_id = ?",
            (discussion_id,),
        ).fetchone()
        return self._to_entity(row) if row else None

    def update(self, summary: DiscussionSummary) -> DiscussionSummary:
        """Update an existing discussion summary."""
        self.conn.execute(
            """UPDATE discussion_summaries
               SET key_agreements=?, key_disagreements=?,
                   overall_sentiment=?, highlights=?
               WHERE discussion_id=?""",
            (
                json.dumps(summary.key_agreements, ensure_ascii=False),
                json.dumps(summary.key_disagreements, ensure_ascii=False),
                summary.overall_sentiment.value,
                json.dumps(summary.highlights, ensure_ascii=False),
                summary.discussion_id,
            ),
        )
        return summary

    def upsert(self, summary: DiscussionSummary) -> DiscussionSummary:
        """Insert or update a discussion summary."""
        existing = self.find_by_discussion_id(summary.discussion_id)
        if existing:
            summary.id = existing.id
            return self.update(summary)
        return self.create(summary)

    def delete(self, discussion_id: int) -> None:
        """Delete summary by discussion_id."""
        self.conn.execute(
            "DELETE FROM discussion_summaries WHERE discussion_id = ?",
            (discussion_id,),
        )

    def _to_entity(self, row: sqlite3.Row) -> DiscussionSummary:
        return DiscussionSummary(
            id=row["id"],
            discussion_id=row["discussion_id"],
            key_agreements=json.loads(row["key_agreements"]),
            key_disagreements=json.loads(row["key_disagreements"]),
            overall_sentiment=Sentiment(row["overall_sentiment"]),
            highlights=json.loads(row["highlights"]),
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "discussion_id": row["discussion_id"],
            "key_agreements": json.loads(row["key_agreements"]),
            "key_disagreements": json.loads(row["key_disagreements"]),
            "overall_sentiment": row["overall_sentiment"],
            "highlights": json.loads(row["highlights"]),
            "created_at": row["created_at"],
        }
