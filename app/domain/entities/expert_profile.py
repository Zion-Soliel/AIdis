"""ExpertProfile value object bound to User.

Per data-auth-alignment-fix.md §3:
- core_viewpoints/debate_style/signature_phrases for AI persona
- rejected_at for 7-day cooldown calculation
- rejection_reason for audit trail
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.enums.expert_status import ExpertStatus


@dataclass
class ExpertProfile:
    """Value object representing an expert's public profile.

    Cannot exist independently — bound to a User aggregate root.
    Lifecycle managed via User cascade deletion.
    """

    id: int | None
    user_id: int
    real_name: str
    title: str
    bio: str
    expertise_tags: list[str]
    status: ExpertStatus
    avatar_url: str | None = None
    # AI persona fields (MVP: optional, filled post-certification)
    core_viewpoints: str | None = None
    debate_style: str | None = None
    signature_phrases: str | None = None
    # Review audit trail
    reviewed_by: int | None = None
    reviewed_at: datetime | None = None
    rejection_reason: str | None = None
    rejected_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def approve(self, reviewer_id: int) -> None:
        """Approve the expert application with audit trail."""
        self.status = ExpertStatus.APPROVED
        self.reviewed_by = reviewer_id
        self.reviewed_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)

    def reject(self, reviewer_id: int, reason: str | None = None) -> None:
        """Reject the expert application with audit trail and cooldown timestamp."""
        self.status = ExpertStatus.REJECTED
        self.reviewed_by = reviewer_id
        self.reviewed_at = datetime.now(timezone.utc)
        self.rejected_at = datetime.now(timezone.utc)
        self.rejection_reason = reason
        self.updated_at = datetime.now(timezone.utc)

    @property
    def is_approved(self) -> bool:
        return self.status == ExpertStatus.APPROVED

    @property
    def is_pending(self) -> bool:
        return self.status == ExpertStatus.PENDING
