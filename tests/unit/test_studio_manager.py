"""Unit tests for StudioManager core logic."""

import asyncio
from unittest.mock import patch

import pytest

from app.application.services.studio_manager import StudioManager, RoomState
from app.domain.entities.discussion import Discussion
from app.domain.entities.discussion_seat import DiscussionSeat
from app.domain.enums.discussion_status import DiscussionStatus
from app.domain.enums.discussion_visibility import DiscussionVisibility
from app.domain.enums.seat_type import SeatType
from app.domain.enums.speech_state import SpeechState
from app.domain.studio.hand_raise_queue import HandRaiseQueue
from app.domain.studio.seat_session import SeatSession


# Mock task to avoid event loop requirement in sync unit tests
class _MockTask:
    def done(self): return False
    def cancel(self): pass


def _mock_create_task(coro):
    return _MockTask()


class TestStudioManager:
    """Test StudioManager room and queue operations."""

    def _make_discussion(self, disc_id=1, status=DiscussionStatus.LIVE):
        return Discussion(
            id=disc_id,
            title="Test",
            description="",
            topic="Test",
            status=status,
            max_seats=4,
            visibility=DiscussionVisibility.PUBLIC,
            created_by=1,
        )

    def _make_seat(self, seat_id, disc_id=1):
        return DiscussionSeat(
            id=seat_id,
            discussion_id=disc_id,
            type=SeatType.EXPERT,
            expert_id=None,
            ai_config_id=None,
            display_name=f"Seat {seat_id}",
            seat_order=seat_id,
        )

    def _make_room(self, disc_id=1, num_seats=3):
        """Create a RoomState with seats in IDLE."""
        disc = self._make_discussion(disc_id)
        room = RoomState(discussion=disc)
        for i in range(1, num_seats + 1):
            seat = self._make_seat(i, disc_id)
            session = SeatSession(seat=seat, speech_state=SpeechState.IDLE)
            room.seats[i] = session
        return room

    def test_hand_raise_idle_to_waiting(self):
        """HAND_RAISE from IDLE transitions to WAITING."""
        mgr = StudioManager()
        room = self._make_room()
        mgr._rooms[1] = room

        result = mgr.handle_hand_raise(1, 1)
        assert result["status"] == "ok"
        assert room.seats[1].speech_state == SpeechState.WAITING
        assert 1 in room.queue
        assert room.queue.position_of(1) == 1

    def test_hand_raise_duplicate_noop(self):
        """Duplicate HAND_RAISE from WAITING is no-op."""
        mgr = StudioManager()
        room = self._make_room()
        mgr._rooms[1] = room

        mgr.handle_hand_raise(1, 1)
        result = mgr.handle_hand_raise(1, 1)
        assert result["detail"] == "already_waiting"
        assert len(room.queue) == 1

    def test_hand_lower_removes_from_queue(self):
        """HAND_LOWER removes from queue and resets to IDLE."""
        mgr = StudioManager()
        room = self._make_room()
        mgr._rooms[1] = room

        mgr.handle_hand_raise(1, 1)
        assert len(room.queue) == 1

        mgr.handle_hand_lower(1, 1)
        assert len(room.queue) == 0
        assert room.seats[1].speech_state == SpeechState.IDLE

    @patch("asyncio.create_task", _mock_create_task)
    def test_invite_to_speak_from_waiting(self):
        """INVITE_TO_SPEAK transitions WAITING → SPEAKING."""
        mgr = StudioManager()
        room = self._make_room()
        mgr._rooms[1] = room

        mgr.handle_hand_raise(1, 1)
        result = mgr.invite_to_speak(1, 1)
        assert result["status"] == "ok"
        assert room.seats[1].speech_state == SpeechState.SPEAKING
        assert 1 not in room.queue  # removed from queue

    @patch("asyncio.create_task", _mock_create_task)
    def test_speaker_exclusive_lock(self):
        """Only one speaker at a time."""
        mgr = StudioManager()
        room = self._make_room()
        mgr._rooms[1] = room

        mgr.handle_hand_raise(1, 1)
        mgr.handle_hand_raise(1, 2)
        mgr.invite_to_speak(1, 1)
        assert room.seats[1].speech_state == SpeechState.SPEAKING

        # Invite seat 2 — seat 1 should be forced to end
        mgr.invite_to_speak(1, 2)
        assert room.seats[1].speech_state == SpeechState.IDLE
        assert room.seats[2].speech_state == SpeechState.SPEAKING

    @patch("asyncio.create_task", _mock_create_task)
    def test_end_speech_returns_to_idle(self):
        """END_SPEECH resets speaker to IDLE."""
        mgr = StudioManager()
        room = self._make_room()
        mgr._rooms[1] = room

        mgr.invite_to_speak(1, 1)
        mgr.end_speech(1, 1, reason="manual")
        assert room.seats[1].speech_state == SpeechState.IDLE

    def test_fifo_queue_order(self):
        """Queue maintains FIFO order."""
        mgr = StudioManager()
        room = self._make_room(num_seats=5)
        mgr._rooms[1] = room

        mgr.handle_hand_raise(1, 3)
        mgr.handle_hand_raise(1, 1)
        mgr.handle_hand_raise(1, 5)

        assert room.queue.to_list() == [3, 1, 5]
        assert room.queue.pop_head() == 3
        assert room.queue.pop_head() == 1
        assert room.queue.pop_head() == 5

    def test_disconnect_while_waiting_removes_from_queue(self):
        """Disconnect removes waiting seat from queue."""
        mgr = StudioManager()
        room = self._make_room()
        mgr._rooms[1] = room

        mgr.handle_hand_raise(1, 1)
        mgr.handle_hand_raise(1, 2)
        assert len(room.queue) == 2

        mgr.handle_disconnect(1, 1)
        assert len(room.queue) == 1
        assert room.queue.to_list() == [2]
        assert room.seats[1].speech_state == SpeechState.IDLE

    def test_room_not_found_raises(self):
        mgr = StudioManager()
        with pytest.raises(Exception):
            mgr.handle_hand_raise(999, 1)
