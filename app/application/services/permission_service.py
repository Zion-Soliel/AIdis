"""PermissionService — unified permission assertions.

Per user-expert-auth-module-doc.md §2, §8.3:
- Accepts domain objects (User, ExpertProfile), not IDs
- is_expert checks BOTH User.role and ExpertProfile.status
"""

import sqlite3

from app.domain.entities.expert_profile import ExpertProfile
from app.domain.entities.user import User
from app.domain.exceptions.auth import ForbiddenError
from app.infrastructure.repositories.expert_repo import ExpertProfileRepository
from app.infrastructure.repositories.user_repo import UserRepository


class PermissionService:
    """Cross-cutting permission assertions.

    Methods accept domain objects — callers are responsible for loading them.
    """

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.user_repo = UserRepository(connection)
        self.expert_repo = ExpertProfileRepository(connection)

    # ── Object-based assertions (canonical per §8.3) ──────────

    @staticmethod
    def is_admin(user: User) -> bool:
        """Check if user is an admin."""
        return user.role.value == "admin"

    @staticmethod
    def is_expert(user: User, profile: ExpertProfile | None) -> bool:
        """Check if user has expert status.

        Per §2: user.role == 'user' AND profile exists AND profile.status == 'approved'
        """
        return (
            user.role.value == "user"
            and profile is not None
            and profile.status.value == "approved"
        )

    @staticmethod
    def can_create_discussion(user: User) -> bool:
        """Check if user can create discussions.

        Per §2: any active user can create discussions.
        """
        return user.status.value == "active"

    # ── Convenience methods (load objects internally) ─────────

    def require_admin(self, user_id: int) -> None:
        """Assert user is admin. Raises ForbiddenError if not."""
        user = self.user_repo.find_by_id(user_id)
        if not user or not self.is_admin(user):
            raise ForbiddenError("Admin access required")

    def require_expert(self, user_id: int) -> None:
        """Assert user has approved expert profile. Raises ForbiddenError if not."""
        user = self.user_repo.find_by_id(user_id)
        profile = self.expert_repo.find_by_user_id(user_id)
        if not user or not self.is_expert(user, profile):
            raise ForbiddenError("Approved expert status required")

    def can_manage_discussion(self, user_id: int, discussion_owner_id: int) -> bool:
        """Check if user can manage a discussion (owner or admin)."""
        if user_id == discussion_owner_id:
            return True
        user = self.user_repo.find_by_id(user_id)
        return user is not None and self.is_admin(user)
