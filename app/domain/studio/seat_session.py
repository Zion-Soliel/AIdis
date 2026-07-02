"""SeatSession — in-memory runtime state wrapping DiscussionSeat.

Per speech-state-machine-and-queue.md §1:
Each seat in a LIVE discussion has an associated runtime session tracking
speech state, WebSocket connection, and timing metadata.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.entities.discussion_seat import DiscussionSeat
from app.domain.enums.speech_state import SpeechState


@dataclass
class SeatSession:
    """Runtime session for a discussion seat during a LIVE discussion.

    This is NOT persisted to DB — it exists only while the discussion is LIVE.
    """

    seat: DiscussionSeat
    speech_state: SpeechState = SpeechState.IDLE
    is_host: bool = False
    joined_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # WebSocket reference — set after connection established
    _ws = None

    def set_ws(self, ws) -> None:
        self._ws = ws

    @property
    def ws(self):
        return self._ws

    @property
    def is_connected(self) -> bool:
        return self._ws is not None

    @property
    def seat_id(self) -> int:
        return self.seat.id

    @property
    def discussion_id(self) -> int:
        return self.seat.discussion_id

    @property
    def display_name(self) -> str:
        return self.seat.display_name

    def transition_to(self, target: SpeechState) -> None:
        """Transition speech state.

        Per speech-state-machine-and-queue.md §1:
        - IDLE → WAITING (HAND_RAISE) or SPEAKING (host INVITE_TO_SPEAK)
        - WAITING → IDLE (HAND_LOWER) or SPEAKING (INVITE_TO_SPEAK)
        - SPEAKING → IDLE (END_SPEECH)
        """
        valid_from = {
            SpeechState.IDLE: (SpeechState.WAITING, SpeechState.SPEAKING),
            SpeechState.WAITING: (SpeechState.IDLE, SpeechState.SPEAKING),
            SpeechState.SPEAKING: (SpeechState.IDLE,),
        }
        allowed = valid_from.get(self.speech_state, ())
        if target not in allowed:
            raise ValueError(
                f"Invalid speech transition: {self.speech_state} → {target}"
            )
        self.speech_state = target
