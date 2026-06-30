"""Discussion domain exceptions."""

from app.domain.exceptions.base import DomainError


class DiscussionNotFoundError(DomainError):
    """Raised when a discussion cannot be found."""

    def __init__(self, discussion_id: int):
        super().__init__(
            message=f"Discussion not found: id={discussion_id}",
            code="DISCUSSION_NOT_FOUND",
        )


class DiscussionSeatNotFoundError(DomainError):
    """Raised when a discussion seat cannot be found."""

    def __init__(self, seat_id: int):
        super().__init__(
            message=f"Discussion seat not found: id={seat_id}",
            code="SEAT_NOT_FOUND",
        )


class DiscussionSeatConflictError(DomainError):
    """Raised when seat_order conflicts within a discussion."""

    def __init__(self, discussion_id: int, seat_order: int):
        super().__init__(
            message=f"Seat order {seat_order} already taken in discussion {discussion_id}",
            code="SEAT_CONFLICT",
        )


class DiscussionStatusTransitionError(DomainError):
    """Raised when an invalid status transition is attempted."""

    def __init__(self, current: str, target: str):
        super().__init__(
            message=f"Cannot transition discussion from '{current}' to '{target}'",
            code="INVALID_STATUS_TRANSITION",
        )
