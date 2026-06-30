"""Generic pagination utilities."""

from typing import Optional


DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


class PaginationParams:
    """Pagination parameters for list queries."""

    def __init__(
        self,
        offset: int = 0,
        limit: int = DEFAULT_PAGE_SIZE,
    ):
        self.offset = max(0, offset)
        self.limit = max(1, min(limit, MAX_PAGE_SIZE))

    @property
    def sql_clause(self) -> str:
        """Return SQL LIMIT/OFFSET clause with parameterized placeholders."""
        return "LIMIT ? OFFSET ?"

    @property
    def sql_params(self) -> tuple:
        """Return SQL parameters for LIMIT/OFFSET."""
        return (self.limit, self.offset)


class PaginatedResult:
    """Wrapper for paginated query results."""

    def __init__(
        self,
        items: list,
        total: int,
        offset: int,
        limit: int,
    ):
        self.items = items
        self.total = total
        self.offset = offset
        self.limit = limit

    @property
    def has_next(self) -> bool:
        return (self.offset + self.limit) < self.total

    @property
    def has_prev(self) -> bool:
        return self.offset > 0

    def to_dict(self) -> dict:
        return {
            "items": self.items,
            "total": self.total,
            "offset": self.offset,
            "limit": self.limit,
            "has_next": self.has_next,
            "has_prev": self.has_prev,
        }
