"""User aggregate root entity."""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.enums.user_role import UserRole


@dataclass
class User:
    """User aggregate root.

    One-to-one with ExpertProfile (value object).
    """

    id: int | None
    email: str
    hashed_password: str
    role: UserRole
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def is_expert(self) -> bool:
        return self.role == UserRole.EXPERT

    def promote_to_expert(self) -> None:
        """Promote user to expert role."""
        if self.role == UserRole.ADMIN:
            raise ValueError("Cannot change admin role")
        self.role = UserRole.EXPERT

    def promote_to_admin(self) -> None:
        """Promote user to admin role."""
        self.role = UserRole.ADMIN
