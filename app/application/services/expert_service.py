"""ExpertService — apply, view profiles, review."""

import sqlite3

from app.domain.entities.expert_profile import ExpertProfile
from app.domain.enums.expert_status import ExpertStatus
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.auth import ForbiddenError
from app.domain.exceptions.expert import (
    ExpertAlreadyExistsError,
    ExpertProfileNotFoundError,
)
from app.domain.exceptions.user import UserNotFoundError
from app.infrastructure.repositories.expert_repo import ExpertProfileRepository
from app.infrastructure.repositories.user_repo import UserRepository
from app.shared.logger import get_logger
from app.shared.pagination import PaginationParams

logger = get_logger(__name__)


class ExpertService:
    """Expert profile domain service."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.expert_repo = ExpertProfileRepository(connection)
        self.user_repo = UserRepository(connection)

    def apply(
        self,
        user_id: int,
        real_name: str,
        title: str,
        bio: str,
        expertise_tags: list[str],
        avatar_url: str | None = None,
    ) -> dict:
        """Submit an expert certification application.

        Args:
            user_id: Applicant user ID.
            real_name: Expert's real name.
            title: Professional title.
            bio: Biography.
            expertise_tags: List of expertise labels.
            avatar_url: Optional avatar URL.

        Returns:
            Dict with created expert profile.

        Raises:
            ExpertAlreadyExistsError: If user already has a profile.
        """
        if self.expert_repo.exists_by_user_id(user_id):
            raise ExpertAlreadyExistsError(user_id)

        profile = ExpertProfile(
            id=None,
            user_id=user_id,
            real_name=real_name,
            title=title,
            bio=bio,
            expertise_tags=expertise_tags,
            status=ExpertStatus.PENDING,
            avatar_url=avatar_url,
        )
        self.expert_repo.create(profile)
        self.conn.commit()

        logger.info(
            f"Expert application submitted: user_id={user_id} name={real_name}"
        )
        return self._profile_to_dict(profile)

    def get_my_profile(self, user_id: int) -> dict:
        """Get the expert profile of the current user.

        Args:
            user_id: Current user ID.

        Returns:
            Dict with expert profile.

        Raises:
            ExpertProfileNotFoundError: If no profile exists.
        """
        profile = self.expert_repo.find_by_user_id(user_id)
        if not profile:
            raise ExpertProfileNotFoundError(user_id=user_id)
        return self._profile_to_dict(profile)

    def get_public_profile(self, expert_id: int) -> dict:
        """Get a public expert profile by ID.

        Args:
            expert_id: Expert profile ID.

        Returns:
            Dict with expert profile (public fields).

        Raises:
            ExpertProfileNotFoundError: If not found.
        """
        profile = self.expert_repo.find_by_id(expert_id)
        if not profile or not profile.is_approved:
            raise ExpertProfileNotFoundError(expert_id=expert_id)
        return self._profile_to_dict(profile)

    def list_approved(
        self, offset: int = 0, limit: int = 20
    ) -> dict:
        """List approved expert profiles with pagination.

        Args:
            offset: Pagination offset.
            limit: Page size.

        Returns:
            Paginated dict with expert profiles.
        """
        pagination = PaginationParams(offset=offset, limit=limit)
        result = self.expert_repo.list_approved(pagination)
        return result.to_dict()

    def review(
        self,
        reviewer_id: int,
        expert_id: int,
        action: str,
    ) -> dict:
        """Approve or reject an expert application (admin only).

        Args:
            reviewer_id: Admin user ID.
            expert_id: Expert profile ID.
            action: 'approve' or 'reject'.

        Returns:
            Dict with updated profile.

        Raises:
            ForbiddenError: If reviewer is not admin.
            ExpertProfileNotFoundError: If profile not found.
        """
        reviewer = self.user_repo.find_by_id(reviewer_id)
        if not reviewer or not reviewer.is_admin:
            raise ForbiddenError("Only admins can review expert applications")

        profile = self.expert_repo.find_by_id(expert_id)
        if not profile:
            raise ExpertProfileNotFoundError(expert_id=expert_id)

        if action == "approve":
            profile.approve(reviewer_id)
            # Promote user to expert role
            user = self.user_repo.find_by_id(profile.user_id)
            if user:
                user.promote_to_expert()
                self.user_repo.update(user)
        elif action == "reject":
            profile.reject(reviewer_id)
        else:
            raise ValueError(f"Invalid review action: {action}")

        self.expert_repo.update(profile)
        self.conn.commit()

        logger.info(
            f"Expert application {action}d: expert_id={expert_id} "
            f"reviewer_id={reviewer_id}"
        )
        return self._profile_to_dict(profile)

    def _profile_to_dict(self, profile: ExpertProfile) -> dict:
        return {
            "id": profile.id,
            "user_id": profile.user_id,
            "real_name": profile.real_name,
            "title": profile.title,
            "bio": profile.bio,
            "expertise_tags": profile.expertise_tags,
            "avatar_url": profile.avatar_url,
            "status": profile.status.value,
            "reviewed_by": profile.reviewed_by,
            "reviewed_at": profile.reviewed_at,
            "created_at": profile.created_at,
            "updated_at": profile.updated_at,
        }
