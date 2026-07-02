"""Unit tests for SpeechState and SeatSession."""

import pytest

from app.domain.entities.discussion_seat import DiscussionSeat
from app.domain.enums.seat_type import SeatType
from app.domain.enums.speech_state import SpeechState
from app.domain.studio.seat_session import SeatSession


class TestSpeechState:
    """Test SpeechState enum and transitions."""

    def test_enum_values(self):
        assert SpeechState.IDLE == "idle"
        assert SpeechState.WAITING == "waiting"
        assert SpeechState.SPEAKING == "speaking"


class TestSeatSession:
    """Test SeatSession runtime state transitions."""

    def _make_seat(self, seat_id=1):
        return DiscussionSeat(
            id=seat_id,
            discussion_id=1,
            type=SeatType.EXPERT,
            expert_id=None,
            ai_config_id=None,
            display_name="Test Seat",
            seat_order=0,
        )

    def test_initial_state_is_idle(self):
        seat = self._make_seat()
        session = SeatSession(seat=seat)
        assert session.speech_state == SpeechState.IDLE

    def test_valid_transition_idle_to_waiting(self):
        seat = self._make_seat()
        session = SeatSession(seat=seat)
        session.transition_to(SpeechState.WAITING)
        assert session.speech_state == SpeechState.WAITING

    def test_valid_transition_waiting_to_speaking(self):
        seat = self._make_seat()
        session = SeatSession(seat=seat, speech_state=SpeechState.WAITING)
        session.transition_to(SpeechState.SPEAKING)
        assert session.speech_state == SpeechState.SPEAKING

    def test_valid_transition_speaking_to_idle(self):
        seat = self._make_seat()
        session = SeatSession(seat=seat, speech_state=SpeechState.SPEAKING)
        session.transition_to(SpeechState.IDLE)
        assert session.speech_state == SpeechState.IDLE

    def test_valid_transition_idle_to_speaking(self):
        """Host can directly INVITE_TO_SPEAK from IDLE."""
        seat = self._make_seat()
        session = SeatSession(seat=seat)
        session.transition_to(SpeechState.SPEAKING)
        assert session.speech_state == SpeechState.SPEAKING

    def test_invalid_transition_speaking_to_waiting(self):
        seat = self._make_seat()
        session = SeatSession(seat=seat, speech_state=SpeechState.SPEAKING)
        with pytest.raises(ValueError):
            session.transition_to(SpeechState.WAITING)

    def test_disconnected_by_default(self):
        seat = self._make_seat()
        session = SeatSession(seat=seat)
        assert session.is_connected is False

    def test_host_flag_defaults_false(self):
        seat = self._make_seat()
        session = SeatSession(seat=seat)
        assert session.is_host is False
