"""User aggregate root entity.

Per data-auth-alignment-fix.md §1-2:
- role only stores 'user' or 'admin' (expert identity via ExpertProfile.status)
- nickname/avatar_url/status/last_login_at added
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.enums.user_role import UserRole
from app.domain.enums.user_status import UserStatus


@dataclass
class User:
    """User aggregate root.

    One-to-one with ExpertProfile (value object).
    """

    id: int | None
    email: str
    hashed_password: str
    role: UserRole = UserRole.USER
    nickname: str = ""
    avatar_url: str | None = None
    status: UserStatus = UserStatus.ACTIVE
    last_login_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def is_active(self) -> bool:
        return self.status == UserStatus.ACTIVE

    def record_login(self) -> None:
        """Record login timestamp."""
        self.last_login_at = datetime.now(timezone.utc)

    def disable(self) -> None:
        """Disable the user account."""
        self.status = UserStatus.DISABLED
        self.updated_at = datetime.now(timezone.utc)

    def enable(self) -> None:
        """Re-enable the user account."""
        self.status = UserStatus.ACTIVE
        self.updated_at = datetime.now(timezone.utc)
