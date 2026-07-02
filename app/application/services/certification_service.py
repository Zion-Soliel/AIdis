"""CertificationService — expert certification lifecycle.

Per user-expert-auth-module-doc.md §8.2:
Handles submit, approve, reject, supplement_persona, reapply.
ExpertService remains for read-only queries (CQRS light separation).
"""

import sqlite3
from datetime import datetime, timezone, timedelta

from app.domain.entities.expert_profile import ExpertProfile
from app.domain.enums.expert_status import ExpertStatus
from app.domain.exceptions.auth import ForbiddenError
from app.domain.exceptions.expert import (
    ExpertAlreadyExistsError,
    ExpertProfileNotFoundError,
)
from app.infrastructure.repositories.expert_repo import ExpertProfileRepository
from app.infrastructure.repositories.user_repo import UserRepository
from app.shared.logger import get_logger

logger = get_logger(__name__)

COOLDOWN_DAYS = 7


class CertificationService:
    """Expert certification lifecycle management (write operations)."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.expert_repo = ExpertProfileRepository(connection)
        self.user_repo = UserRepository(connection)

    def submit(
        self,
        user_id: int,
        real_name: str,
        title: str,
        bio: str,
        expertise_tags: list[str],
        avatar_url: str | None = None,
    ) -> dict:
        """Submit a new expert certification application.

        Validates:
        - No existing pending or approved profile
        - If a rejected profile exists, checks 7-day cooldown

        Raises:
            ExpertAlreadyExistsError: If user has pending/approved profile.
            ForbiddenError: If within cooldown period.
        """
        existing = self.expert_repo.find_by_user_id(user_id)
        if existing:
            if existing.status in (ExpertStatus.PENDING, ExpertStatus.APPROVED):
                raise ExpertAlreadyExistsError(user_id)
            # Rejected — check cooldown
            if existing.rejected_at:
                rejected_time = existing.rejected_at
                if isinstance(rejected_time, str):
                    rejected_time = datetime.fromisoformat(rejected_time)
                if datetime.now(timezone.utc) - rejected_time < timedelta(days=COOLDOWN_DAYS):
                    days_left = COOLDOWN_DAYS - (
                        datetime.now(timezone.utc) - rejected_time
                    ).days
                    raise ForbiddenError(
                        f"Cooldown active. {days_left} day(s) remaining before reapply."
                    )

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
            f"event=certification_submitted user_id={user_id} expert_id={profile.id}"
        )
        return self._profile_to_dict(profile)

    def approve(self, expert_id: int, reviewer_id: int) -> dict:
        """Approve an expert application (admin only).

        Raises:
            ExpertProfileNotFoundError: If profile not found.
        """
        profile = self.expert_repo.find_by_id(expert_id)
        if not profile:
            raise ExpertProfileNotFoundError(expert_id=expert_id)

        profile.approve(reviewer_id)
        self.expert_repo.update(profile)
        self.conn.commit()

        logger.info(
            f"event=certification_approved expert_id={expert_id} reviewer_id={reviewer_id}"
        )
        return self._profile_to_dict(profile)

    def reject(self, expert_id: int, reviewer_id: int, reason: str) -> dict:
        """Reject an expert application with reason.

        Validates reason length (>= 10 chars per §6).

        Raises:
            ExpertProfileNotFoundError: If profile not found.
            ValueError: If reason too short.
        """
        if len(reason.strip()) < 10:
            raise ValueError("Rejection reason must be at least 10 characters")

        profile = self.expert_repo.find_by_id(expert_id)
        if not profile:
            raise ExpertProfileNotFoundError(expert_id=expert_id)

        profile.reject(reviewer_id, reason=reason)
        self.expert_repo.update(profile)
        self.conn.commit()

        logger.info(
            f"event=certification_rejected expert_id={expert_id} "
            f"reviewer_id={reviewer_id}"
        )
        return self._profile_to_dict(profile)

    def supplement_persona(
        self,
        user_id: int,
        core_viewpoints: str | None = None,
        debate_style: str | None = None,
        signature_phrases: str | None = None,
    ) -> dict:
        """Supplement AI persona fields (approved experts only).

        Raises:
            ExpertProfileNotFoundError: If no approved profile found.
            ForbiddenError: If profile not in approved status.
        """
        profile = self.expert_repo.find_by_user_id(user_id)
        if not profile:
            raise ExpertProfileNotFoundError(user_id=user_id)

        if not profile.is_approved:
            raise ForbiddenError("Only approved experts can supplement persona")

        if core_viewpoints is not None:
            profile.core_viewpoints = core_viewpoints
        if debate_style is not None:
            profile.debate_style = debate_style
        if signature_phrases is not None:
            profile.signature_phrases = signature_phrases

        self.expert_repo.update(profile)
        self.conn.commit()

        logger.info(
            f"event=persona_updated user_id={user_id}"
        )
        return self._profile_to_dict(profile)

    def reapply(
        self,
        user_id: int,
        real_name: str,
        title: str,
        bio: str,
        expertise_tags: list[str],
        avatar_url: str | None = None,
    ) -> dict:
        """Reapply after cooldown: reset rejected profile to pending.

        Validates cooldown has passed.

        Raises:
            ExpertProfileNotFoundError: If no rejected profile exists.
            ForbiddenError: If cooldown not yet passed.
        """
        existing = self.expert_repo.find_by_user_id(user_id)
        if not existing:
            raise ExpertProfileNotFoundError(user_id=user_id)

        if existing.status != ExpertStatus.REJECTED:
            raise ForbiddenError("Only rejected profiles can reapply")

        # Check cooldown
        if existing.rejected_at:
            rejected_time = existing.rejected_at
            if isinstance(rejected_time, str):
                rejected_time = datetime.fromisoformat(rejected_time)
            if datetime.now(timezone.utc) - rejected_time < timedelta(days=COOLDOWN_DAYS):
                days_left = COOLDOWN_DAYS - (
                    datetime.now(timezone.utc) - rejected_time
                ).days
                raise ForbiddenError(
                    f"Cooldown active. {days_left} day(s) remaining."
                )

        # Reset to pending with new data
        existing.status = ExpertStatus.PENDING
        existing.real_name = real_name
        existing.title = title
        existing.bio = bio
        existing.expertise_tags = expertise_tags
        existing.avatar_url = avatar_url
        existing.rejection_reason = None
        existing.rejected_at = None
        existing.reviewed_by = None
        existing.reviewed_at = None

        self.expert_repo.update(existing)
        self.conn.commit()

        logger.info(
            f"event=certification_submitted user_id={user_id} expert_id={existing.id}"
        )
        return self._profile_to_dict(existing)

    def _profile_to_dict(self, profile: ExpertProfile) -> dict:
        return {
            "id": profile.id,
            "user_id": profile.user_id,
            "real_name": profile.real_name,
            "title": profile.title,
            "bio": profile.bio,
            "expertise_tags": profile.expertise_tags,
            "avatar_url": profile.avatar_url,
            "core_viewpoints": profile.core_viewpoints,
            "debate_style": profile.debate_style,
            "signature_phrases": profile.signature_phrases,
            "status": profile.status.value,
            "reviewed_by": profile.reviewed_by,
            "reviewed_at": profile.reviewed_at,
            "rejection_reason": profile.rejection_reason,
            "rejected_at": profile.rejected_at,
            "created_at": profile.created_at,
            "updated_at": profile.updated_at,
        }
