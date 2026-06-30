"""Base domain exception."""


class DomainError(Exception):
    """Base class for all domain exceptions."""

    def __init__(self, message: str, code: str = "DOMAIN_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)
