"""User role enumeration.

Per data-auth-alignment-fix.md §1: expert identity is determined by
ExpertProfile.status, NOT by User.role. Only 'user' and 'admin' exist.
"""

from enum import StrEnum


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"
