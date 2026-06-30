"""AIConfig value object — referenced by DiscussionSeat."""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.enums.ai_style import AIStyle


@dataclass
class AIConfig:
    """AI角色配置值对象。

    Can be referenced by multiple DiscussionSeats across different Discussions.
    """

    id: int | None
    name: str
    system_prompt: str
    style: AIStyle
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
