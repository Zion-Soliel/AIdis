"""StudioManager — singleton managing LIVE discussion rooms.

Per speech-state-machine-and-queue.md + discussion-lifecycle-and-timer.md:
- Room lifecycle: start_discussion / end_discussion
- Speech state machine: IDLE ⇄ WAITING ⇄ SPEAKING
- Hand-raise FIFO queue per discussion
- Speaker exclusive lock (max 1 speaker)
- asyncio timer per speaker with SET_TIMER support
- Host disconnect → 1h auto-end
- Auto-advance on speaker end/timeout/disconnect
"""

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from app.domain.entities.discussion import Discussion
from app.domain.entities.discussion_seat import DiscussionSeat
from app.domain.enums.discussion_status import DiscussionStatus
from app.domain.enums.speech_state import SpeechState
from app.domain.exceptions.discussion import DiscussionNotFoundError
from app.domain.studio.hand_raise_queue import HandRaiseQueue
from app.domain.studio.seat_session import SeatSession
from app.shared.logger import get_logger

logger = get_logger(__name__)

DEFAULT_SPEAK_DURATION = 180  # 3 minutes
TIMER_WARNING_AT = 30  # seconds remaining
HOST_TIMEOUT_SECONDS = 3600  # 1 hour


@dataclass
class RoomState:
    """In-memory state for a LIVE discussion room."""

    discussion: Discussion
    seats: dict[int, SeatSession] = field(default_factory=dict)  # seat_id → SeatSession
    queue: HandRaiseQueue = field(default_factory=HandRaiseQueue)
    timer_task: Optional[asyncio.Task] = None
    timer_state: dict = field(default_factory=lambda: {"remaining": DEFAULT_SPEAK_DURATION})
    host_seat_id: Optional[int] = None
    host_timeout_task: Optional[asyncio.Task] = None

    @property
    def host_ws(self):
        if self.host_seat_id and self.host_seat_id in self.seats:
            return self.seats[self.host_seat_id].ws
        return None


class StudioManager:
    """Singleton manager for all LIVE discussion rooms.

    All state is in-memory — destroyed when the process restarts.
    """

    def __init__(self):
        self._rooms: dict[int, RoomState] = {}

    # ── Room lifecycle ─────────────────────────────────────────

    def start_discussion(
        self,
        discussion: Discussion,
        seats: list[DiscussionSeat],
        host_user_id: int,
        host_ws,
    ) -> RoomState:
        """Activate a discussion: transition to LIVE, create room state.

        Per discussion-lifecycle-and-timer.md §1.2.
        """
        if discussion.id in self._rooms:
            raise ValueError(f"Discussion {discussion.id} already live")

        discussion.transition_to(DiscussionStatus.LIVE)

        room = RoomState(discussion=discussion)
        for seat in seats:
            session = SeatSession(seat=seat, speech_state=SpeechState.IDLE)
            if seat.id and seat.expert_id:
                # Host = the user who matches created_by
                # In MVP, host is determined by which seat belongs to the creator
                pass
            room.seats[seat.id] = session

        # Determine host seat — the seat matching the host_user_id via expert_id
        # In MVP: host = discussion creator, identified by expert_id == user's expert profile
        for seat in seats:
            if seat.expert_id:
                # Simplification: host is the seat that matches by expert profile via user
                # We need to resolve expert_id → user_id. For now, accept host_seat_id via param.
                pass

        room.host_ws = host_ws
        self._rooms[discussion.id] = room

        logger.info(
            f"event=discussion_started discussion_id={discussion.id} "
            f"timer_default={DEFAULT_SPEAK_DURATION}"
        )
        return room

    def end_discussion(
        self, discussion_id: int, reason: str = "host_ended"
    ) -> None:
        """Deactivate a discussion: end current speech, close room.

        Per discussion-lifecycle-and-timer.md §1.3.
        """
        room = self._rooms.get(discussion_id)
        if not room:
            return

        # Cancel timer
        self._cancel_timer(room)

        # End current speaker
        speaker = self._current_speaker(room)
        if speaker:
            speaker.speech_state = SpeechState.IDLE
            self.broadcast(discussion_id, {
                "type": "SPEAKER_CHANGE",
                "payload": {"speaker_seat_id": None, "reason": "discussion_ended"},
            })

        # Transition DB status
        room.discussion.transition_to(DiscussionStatus.ENDED)

        # Broadcast end
        self.broadcast(discussion_id, {
            "type": "DISCUSSION_ENDED",
            "payload": {
                "discussion_id": discussion_id,
                "ended_at": datetime.now(timezone.utc).isoformat(),
                "reason": reason,
            },
        })

        # Cancel host timeout
        if room.host_timeout_task:
            room.host_timeout_task.cancel()

        # Cleanup
        room.queue.clear()
        del self._rooms[discussion_id]

        logger.info(
            f"event=discussion_ended discussion_id={discussion_id} reason={reason}"
        )

    # ── Speech state machine ────────────────────────────────────

    def handle_hand_raise(self, discussion_id: int, seat_id: int) -> dict:
        """Handle HAND_RAISE: IDLE → WAITING, append to queue.

        Per speech-state-machine-and-queue.md §1.2 (WAITING entry).
        """
        room = self._get_room(discussion_id)
        session = self._get_session(room, seat_id)

        if session.speech_state == SpeechState.WAITING:
            return {"status": "ok", "detail": "already_waiting"}  # no-op
        if session.speech_state == SpeechState.SPEAKING:
            return {"status": "ok", "detail": "already_speaking"}  # no-op

        session.transition_to(SpeechState.WAITING)
        room.queue.push(seat_id)
        position = room.queue.position_of(seat_id)

        self.broadcast(discussion_id, {
            "type": "USER_HAND_RAISED",
            "payload": {"seat_id": seat_id, "queue_position": position},
        })

        logger.info(
            f"event=hand_raised discussion_id={discussion_id} "
            f"seat_id={seat_id} position={position}"
        )
        return {"status": "ok", "queue_position": position}

    def handle_hand_lower(self, discussion_id: int, seat_id: int) -> dict:
        """Handle HAND_LOWER: WAITING → IDLE, remove from queue.

        Per speech-state-machine-and-queue.md §1.2 (WAITING exit).
        """
        room = self._get_room(discussion_id)
        session = self._get_session(room, seat_id)

        if session.speech_state != SpeechState.WAITING:
            return {"status": "ok", "detail": "not_waiting"}

        session.transition_to(SpeechState.IDLE)
        room.queue.remove(seat_id)

        self.broadcast(discussion_id, {
            "type": "USER_HAND_LOWERED",
            "payload": {"seat_id": seat_id},
        })

        logger.info(
            f"event=hand_lowered discussion_id={discussion_id} seat_id={seat_id}"
        )
        return {"status": "ok"}

    def invite_to_speak(self, discussion_id: int, target_seat_id: int) -> dict:
        """Handle INVITE_TO_SPEAK: enforce exclusive lock, start timer.

        Per speech-state-machine-and-queue.md §3.
        """
        room = self._get_room(discussion_id)
        session = self._get_session(room, target_seat_id)

        # Exclusive lock: end current speaker first
        current = self._current_speaker(room)
        if current and current.seat_id != target_seat_id:
            self._end_speech_internal(room, current, reason="replaced")

        # Transition target to SPEAKING
        if session.speech_state == SpeechState.WAITING:
            room.queue.remove(target_seat_id)
        session.transition_to(SpeechState.SPEAKING)

        # Start timer
        room.timer_state = {"remaining": DEFAULT_SPEAK_DURATION}
        room.timer_task = asyncio.create_task(
            self._speaker_timer(discussion_id, target_seat_id, room.timer_state)
        )

        self.broadcast(discussion_id, {
            "type": "SPEAKER_CHANGE",
            "payload": {
                "speaker_seat_id": target_seat_id,
                "display_name": session.display_name,
                "remaining": room.timer_state["remaining"],
            },
        })

        logger.info(
            f"event=speaker_invited discussion_id={discussion_id} "
            f"seat_id={target_seat_id}"
        )
        return {"status": "ok", "remaining": room.timer_state["remaining"]}

    def end_speech(self, discussion_id: int, seat_id: int, reason: str = "manual") -> dict:
        """Handle END_SPEECH: SPEAKING → IDLE, auto-advance queue.

        Per speech-state-machine-and-queue.md §1.2 (SPEAKING exit).
        """
        room = self._get_room(discussion_id)
        session = self._get_session(room, seat_id)

        if session.speech_state != SpeechState.SPEAKING:
            return {"status": "ok", "detail": "not_speaking"}

        self._end_speech_internal(room, session, reason)

        # Auto-advance
        next_seat = room.queue.pop_head()
        if next_seat:
            self.invite_to_speak(discussion_id, next_seat)

        return {"status": "ok"}

    def set_timer(self, discussion_id: int, new_remaining: int) -> dict:
        """Handle SET_TIMER: modify current speaker's remaining time.

        Per discussion-lifecycle-and-timer.md §3.
        """
        room = self._get_room(discussion_id)
        current = self._current_speaker(room)
        if not current:
            raise ValueError("No active speaker")

        room.timer_state["remaining"] = new_remaining

        self.broadcast(discussion_id, {
            "type": "TIMER_TICK",
            "payload": {
                "seat_id": current.seat_id,
                "remaining": new_remaining,
                "discussion_id": discussion_id,
            },
        })

        logger.info(
            f"event=timer_set discussion_id={discussion_id} "
            f"seat_id={current.seat_id} remaining={new_remaining}"
        )
        return {"status": "ok", "remaining": new_remaining}

    # ── Connection management ──────────────────────────────────

    def join_room(self, discussion_id: int, seat_id: int, ws) -> SeatSession:
        """Register a WebSocket connection for a seat."""
        room = self._get_room(discussion_id)
        session = self._get_session(room, seat_id)
        session.set_ws(ws)

        logger.info(
            f"event=seat_joined discussion_id={discussion_id} seat_id={seat_id}"
        )
        return session

    def handle_disconnect(self, discussion_id: int, seat_id: int) -> None:
        """Handle WebSocket disconnect for a seat.

        Per speech-state-machine-and-queue.md §4.
        """
        room = self._rooms.get(discussion_id)
        if not room:
            return

        session = room.seats.get(seat_id)
        if not session:
            return

        session.set_ws(None)

        # Remove from queue if waiting
        if session.speech_state == SpeechState.WAITING:
            session.transition_to(SpeechState.IDLE)
            room.queue.remove(seat_id)
            self.broadcast(discussion_id, {
                "type": "USER_HAND_LOWERED",
                "payload": {"seat_id": seat_id, "reason": "disconnected"},
            })

        # End speech if speaking + auto-advance
        if session.speech_state == SpeechState.SPEAKING:
            self._cancel_timer(room)
            session.speech_state = SpeechState.IDLE
            self.broadcast(discussion_id, {
                "type": "SPEAKER_CHANGE",
                "payload": {"speaker_seat_id": None, "reason": "disconnected"},
            })

            next_seat = room.queue.pop_head()
            if next_seat:
                self.invite_to_speak(discussion_id, next_seat)

        # Host disconnect → start 1h timeout
        if seat_id == room.host_seat_id:
            room.host_timeout_task = asyncio.create_task(
                self._host_timeout(discussion_id)
            )

        logger.info(
            f"event=seat_disconnected discussion_id={discussion_id} seat_id={seat_id}"
        )

    def handle_host_reconnect(self, discussion_id: int, ws) -> None:
        """Cancel host timeout on reconnect.

        Per discussion-lifecycle-and-timer.md §4.3.
        """
        room = self._rooms.get(discussion_id)
        if not room:
            return

        if room.host_timeout_task:
            room.host_timeout_task.cancel()
            room.host_timeout_task = None

        room.host_ws = ws
        self.broadcast(discussion_id, {
            "type": "HOST_RECONNECTED",
            "payload": {"discussion_id": discussion_id},
        })

        logger.info(f"event=host_reconnected discussion_id={discussion_id}")

    # ── Broadcasting ───────────────────────────────────────────

    def broadcast(self, discussion_id: int, message: dict) -> None:
        """Send a message to all connected seats in a room."""
        room = self._rooms.get(discussion_id)
        if not room:
            return

        data = json.dumps(message, ensure_ascii=False)
        # Schedule sends — we can't call async websocket.send from sync context
        for session in room.seats.values():
            if session.ws:
                try:
                    # Use asyncio.run_coroutine_threadsafe for sync→async bridge
                    asyncio.ensure_future(self._safe_send(session.ws, data))
                except Exception:
                    pass

    @staticmethod
    async def _safe_send(ws, data: str) -> None:
        """Send data to a WebSocket, ignoring connection errors."""
        try:
            await ws.send_text(data)
        except Exception:
            pass

    # ── Internal helpers ───────────────────────────────────────

    def _get_room(self, discussion_id: int) -> RoomState:
        room = self._rooms.get(discussion_id)
        if not room:
            raise DiscussionNotFoundError(discussion_id)
        return room

    @staticmethod
    def _get_session(room: RoomState, seat_id: int) -> SeatSession:
        session = room.seats.get(seat_id)
        if not session:
            raise DiscussionNotFoundError(seat_id=seat_id)
        return session

    @staticmethod
    def _current_speaker(room: RoomState) -> Optional[SeatSession]:
        for s in room.seats.values():
            if s.speech_state == SpeechState.SPEAKING:
                return s
        return None

    def _end_speech_internal(
        self, room: RoomState, session: SeatSession, reason: str
    ) -> None:
        """Cancel timer, reset state, broadcast."""
        self._cancel_timer(room)
        session.speech_state = SpeechState.IDLE
        self.broadcast(room.discussion.id, {
            "type": "SPEAKER_CHANGE",
            "payload": {
                "speaker_seat_id": None,
                "previous_seat_id": session.seat_id,
                "reason": reason,
            },
        })

    def _cancel_timer(self, room: RoomState) -> None:
        if room.timer_task and not room.timer_task.done():
            room.timer_task.cancel()

    async def _speaker_timer(
        self, discussion_id: int, seat_id: int, state: dict
    ) -> None:
        """Async timer coroutine. Per §2.1-2.2.

        Uses shared mutable dict so SET_TIMER can adjust remaining in real-time.
        """
        try:
            while state["remaining"] > 0:
                await asyncio.sleep(1)
                state["remaining"] -= 1

                self.broadcast(discussion_id, {
                    "type": "TIMER_TICK",
                    "payload": {
                        "discussion_id": discussion_id,
                        "seat_id": seat_id,
                        "remaining": state["remaining"],
                    },
                })

                if state["remaining"] == TIMER_WARNING_AT:
                    self.broadcast(discussion_id, {
                        "type": "TIMER_WARNING",
                        "payload": {
                            "discussion_id": discussion_id,
                            "seat_id": seat_id,
                            "remaining": state["remaining"],
                        },
                    })

            # Timeout: force end speech + auto-advance
            self.end_speech(discussion_id, seat_id, reason="timeout")

        except asyncio.CancelledError:
            # Timer cancelled by END_SPEECH / END_DISCUSSION — silent
            return

    async def _host_timeout(self, discussion_id: int) -> None:
        """1-hour countdown after host disconnect. Auto-ends discussion."""
        try:
            await asyncio.sleep(HOST_TIMEOUT_SECONDS)
            self.end_discussion(discussion_id, reason="host_timeout")
        except asyncio.CancelledError:
            return


# Singleton instance
studio = StudioManager()
