"""User account status enumeration.

Per data-auth-alignment-fix.md §2: accounts have active/disabled status.
"""

from enum import StrEnum


class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"
