"""Message domain exceptions."""

from app.domain.exceptions.base import DomainError


class MessageNotFoundError(DomainError):
    """Raised when a message cannot be found."""

    def __init__(self, message_id: int):
        super().__init__(
            message=f"Message not found: id={message_id}",
            code="MESSAGE_NOT_FOUND",
        )
