"""Speech state enumeration — per DiscussionSeat runtime state.

Per speech-state-machine-and-queue.md §1:
Each seat tracks its speech state: IDLE (not in queue, not speaking),
WAITING (in hand-raise queue), SPEAKING (active speaker).
"""

from enum import StrEnum


class SpeechState(StrEnum):
    IDLE = "idle"
    WAITING = "waiting"
    SPEAKING = "speaking"
