"""User role enumeration."""

from enum import StrEnum


class UserRole(StrEnum):
    USER = "user"
    EXPERT = "expert"
    ADMIN = "admin"
