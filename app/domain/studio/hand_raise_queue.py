"""Hand-raise FIFO queue per discussion.

Per speech-state-machine-and-queue.md §2:
- Ordered list of seat_id, first-in-first-out
- push(seat_id): append to tail, no-op if already present
- remove(seat_id): exact remove
- pop_head(): return and remove head, None if empty
- peek_head(): read-only head access
"""

from typing import Optional


class HandRaiseQueue:
    """FIFO queue for hand-raise ordering within a discussion."""

    def __init__(self):
        self._queue: list[int] = []

    def push(self, seat_id: int) -> None:
        """Append to queue tail. No-op if already in queue."""
        if seat_id not in self._queue:
            self._queue.append(seat_id)

    def remove(self, seat_id: int) -> None:
        """Remove seat_id from queue if present."""
        if seat_id in self._queue:
            self._queue.remove(seat_id)

    def pop_head(self) -> Optional[int]:
        """Remove and return the head of the queue. None if empty."""
        if self._queue:
            return self._queue.pop(0)
        return None

    def peek_head(self) -> Optional[int]:
        """Return head without removing. None if empty."""
        return self._queue[0] if self._queue else None

    def position_of(self, seat_id: int) -> int:
        """Return 1-indexed position of seat_id. 0 if not in queue."""
        try:
            return self._queue.index(seat_id) + 1
        except ValueError:
            return 0

    def clear(self) -> None:
        """Empty the queue."""
        self._queue.clear()

    def __len__(self) -> int:
        return len(self._queue)

    def __contains__(self, seat_id: int) -> bool:
        return seat_id in self._queue

    def to_list(self) -> list[int]:
        """Return a copy of the queue as a list."""
        return list(self._queue)
