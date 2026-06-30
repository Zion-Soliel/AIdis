"""PermissionService — unified permission assertions.

Per data-auth-alignment-fix.md §1:
Expert identity is determined by BOTH User.role and ExpertProfile.status,
NOT by User.role alone. This service provides canonical permission checks
for all downstream modules.
"""

import sqlite3

from app.domain.exceptions.auth import ForbiddenError
from app.infrastructure.repositories.expert_repo import ExpertProfileRepository
from app.infrastructure.repositories.user_repo import UserRepository


class PermissionService:
    """Cross-cutting permission assertions.

    Use this instead of checking User.role directly.
    """

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.user_repo = UserRepository(connection)
        self.expert_repo = ExpertProfileRepository(connection)

    def require_admin(self, user_id: int) -> None:
        """Assert user is an admin.

        Raises:
            ForbiddenError: If user is not admin.
        """
        user = self.user_repo.find_by_id(user_id)
        if not user or not user.is_admin:
            raise ForbiddenError("Admin access required")

    def is_expert(self, user_id: int) -> bool:
        """Check if user has an approved expert profile.

        Per §1: expert = ExpertProfile.status == 'approved',
        NOT User.role == 'expert'.
        """
        profile = self.expert_repo.find_by_user_id(user_id)
        return profile is not None and profile.is_approved

    def require_expert(self, user_id: int) -> None:
        """Assert user has an approved expert profile.

        Raises:
            ForbiddenError: If not an approved expert.
        """
        if not self.is_expert(user_id):
            raise ForbiddenError("Approved expert status required")

    def can_participate_in_discussion(self, user_id: int) -> bool:
        """Check if user can participate in discussions.

        Active users can always participate; admin/expert status
        grants additional privileges but is not required.
        """
        user = self.user_repo.find_by_id(user_id)
        return user is not None and user.is_active

    def can_manage_discussion(self, user_id: int, discussion_owner_id: int) -> bool:
        """Check if user can manage a discussion.

        True if user is admin or the discussion owner.
        """
        if user_id == discussion_owner_id:
            return True
        user = self.user_repo.find_by_id(user_id)
        return user is not None and user.is_admin
