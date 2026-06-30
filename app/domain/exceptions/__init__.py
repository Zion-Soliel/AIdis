from app.domain.exceptions.base import DomainError
from app.domain.exceptions.auth import UnauthorizedError, ForbiddenError
from app.domain.exceptions.user import UserNotFoundError, UserAlreadyExistsError
from app.domain.exceptions.expert import ExpertProfileNotFoundError, ExpertAlreadyExistsError
from app.domain.exceptions.discussion import (
    DiscussionNotFoundError,
    DiscussionSeatNotFoundError,
    DiscussionSeatConflictError,
    DiscussionStatusTransitionError,
)
from app.domain.exceptions.message import MessageNotFoundError
from app.domain.exceptions.analysis import AnalysisEventNotFoundError, SummaryNotFoundError

__all__ = [
    "DomainError",
    "UnauthorizedError",
    "ForbiddenError",
    "UserNotFoundError",
    "UserAlreadyExistsError",
    "ExpertProfileNotFoundError",
    "ExpertAlreadyExistsError",
    "DiscussionNotFoundError",
    "DiscussionSeatNotFoundError",
    "DiscussionSeatConflictError",
    "DiscussionStatusTransitionError",
    "MessageNotFoundError",
    "AnalysisEventNotFoundError",
    "SummaryNotFoundError",
]
