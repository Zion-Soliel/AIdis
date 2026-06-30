"""AnalysisService — retrieve analysis events and summaries."""

import sqlite3
from typing import Optional

from app.domain.enums.analysis_event_type import AnalysisEventType
from app.domain.exceptions.analysis import SummaryNotFoundError
from app.domain.exceptions.discussion import DiscussionNotFoundError
from app.infrastructure.repositories.analysis_repo import AnalysisEventRepository
from app.infrastructure.repositories.discussion_repo import DiscussionRepository
from app.infrastructure.repositories.summary_repo import DiscussionSummaryRepository
from app.shared.pagination import PaginationParams


class AnalysisService:
    """Analysis events and summary retrieval domain service."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.analysis_repo = AnalysisEventRepository(connection)
        self.summary_repo = DiscussionSummaryRepository(connection)
        self.discussion_repo = DiscussionRepository(connection)

    def get_events(
        self,
        discussion_id: int,
        event_type: Optional[str] = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict:
        """Get analysis events for a discussion.

        Args:
            discussion_id: Discussion ID.
            event_type: Optional event type filter.
            offset: Pagination offset.
            limit: Page size.

        Returns:
            Paginated dict with analysis events.

        Raises:
            DiscussionNotFoundError: If discussion not found.
        """
        discussion = self.discussion_repo.find_by_id(discussion_id)
        if not discussion:
            raise DiscussionNotFoundError(discussion_id)

        pagination = PaginationParams(offset=offset, limit=limit)
        result = self.analysis_repo.list_by_discussion(
            discussion_id=discussion_id,
            event_type=AnalysisEventType(event_type) if event_type else None,
            pagination=pagination,
        )
        return result.to_dict()

    def get_summary(self, discussion_id: int) -> dict:
        """Get the discussion summary.

        Args:
            discussion_id: Discussion ID.

        Returns:
            Dict with summary.

        Raises:
            DiscussionNotFoundError: If discussion not found.
            SummaryNotFoundError: If summary not yet generated.
        """
        discussion = self.discussion_repo.find_by_id(discussion_id)
        if not discussion:
            raise DiscussionNotFoundError(discussion_id)

        summary = self.summary_repo.find_by_discussion_id(discussion_id)
        if not summary:
            raise SummaryNotFoundError(discussion_id)

        return {
            "id": summary.id,
            "discussion_id": summary.discussion_id,
            "key_agreements": summary.key_agreements,
            "key_disagreements": summary.key_disagreements,
            "overall_sentiment": summary.overall_sentiment.value,
            "highlights": summary.highlights,
            "created_at": summary.created_at,
        }
