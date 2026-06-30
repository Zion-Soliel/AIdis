"""Expert profile domain exceptions."""

from app.domain.exceptions.base import DomainError


class ExpertProfileNotFoundError(DomainError):
    """Raised when an expert profile cannot be found."""

    def __init__(self, expert_id: int | None = None, user_id: int | None = None):
        identifier = f"id={expert_id}" if expert_id else f"user_id={user_id}"
        super().__init__(
            message=f"Expert profile not found: {identifier}",
            code="EXPERT_NOT_FOUND",
        )


class ExpertAlreadyExistsError(DomainError):
    """Raised when a user already has an expert profile."""

    def __init__(self, user_id: int):
        super().__init__(
            message=f"User {user_id} already has an expert profile",
            code="EXPERT_ALREADY_EXISTS",
        )
