"""ExpertiseTags value object."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ExpertiseTags:
    """Value object for expert expertise tags, stored as JSON array in DB."""

    tags: list[str] = field(default_factory=list)

    def __post_init__(self):
        # Deduplicate and sort
        unique = list(dict.fromkeys(t.strip().lower() for t in self.tags if t.strip()))
        unique.sort()
        object.__setattr__(self, "tags", unique)

    def to_json(self) -> str:
        """Serialize to JSON string for DB storage."""
        import json
        return json.dumps(self.tags, ensure_ascii=False)

    @classmethod
    def from_json(cls, value: str) -> "ExpertiseTags":
        """Deserialize from JSON string from DB."""
        import json
        tags = json.loads(value) if value else []
        return cls(tags=tags)

    def __contains__(self, tag: str) -> bool:
        return tag.lower() in self.tags

    def __len__(self) -> int:
        return len(self.tags)

    def __bool__(self) -> bool:
        return bool(self.tags)
