"""Expert profile status enumeration."""

from enum import StrEnum


class ExpertStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
