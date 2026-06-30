"""ExpertProfile value object bound to User."""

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
    reviewed_by: int | None = None
    reviewed_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def approve(self, reviewer_id: int) -> None:
        """Approve the expert application with audit trail."""
        self.status = ExpertStatus.APPROVED
        self.reviewed_by = reviewer_id
        self.reviewed_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)

    def reject(self, reviewer_id: int) -> None:
        """Reject the expert application with audit trail."""
        self.status = ExpertStatus.REJECTED
        self.reviewed_by = reviewer_id
        self.reviewed_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)

    @property
    def is_approved(self) -> bool:
        return self.status == ExpertStatus.APPROVED
