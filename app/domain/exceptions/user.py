"""User domain exceptions."""

from app.domain.exceptions.base import DomainError


class UserNotFoundError(DomainError):
    """Raised when a user cannot be found."""

    def __init__(self, user_id: int | None = None, email: str | None = None):
        identifier = f"id={user_id}" if user_id else f"email={email}"
        super().__init__(
            message=f"User not found: {identifier}",
            code="USER_NOT_FOUND",
        )


class UserAlreadyExistsError(DomainError):
    """Raised when attempting to create a user with a duplicate email."""

    def __init__(self, email: str):
        super().__init__(
            message=f"User with email '{email}' already exists",
            code="USER_ALREADY_EXISTS",
        )
