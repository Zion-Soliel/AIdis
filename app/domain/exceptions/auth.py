"""Authentication and authorization domain exceptions."""

from app.domain.exceptions.base import DomainError


class UnauthorizedError(DomainError):
    """Raised when no valid credentials are provided."""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(message, code="UNAUTHORIZED")


class ForbiddenError(DomainError):
    """Raised when credentials are valid but insufficient permissions."""

    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(message, code="FORBIDDEN")
