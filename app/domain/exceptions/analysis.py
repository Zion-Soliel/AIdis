"""Analysis domain exceptions."""

from app.domain.exceptions.base import DomainError


class AnalysisEventNotFoundError(DomainError):
    """Raised when an analysis event cannot be found."""

    def __init__(self, event_id: int):
        super().__init__(
            message=f"Analysis event not found: id={event_id}",
            code="ANALYSIS_EVENT_NOT_FOUND",
        )


class SummaryNotFoundError(DomainError):
    """Raised when a discussion summary cannot be found."""

    def __init__(self, discussion_id: int):
        super().__init__(
            message=f"Discussion summary not found for discussion: id={discussion_id}",
            code="SUMMARY_NOT_FOUND",
        )
