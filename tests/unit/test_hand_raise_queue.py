"""Unit tests for HandRaiseQueue FIFO."""

from app.domain.studio.hand_raise_queue import HandRaiseQueue


class TestHandRaiseQueue:
    """Test FIFO hand-raise queue operations."""

    def test_push_adds_to_tail(self):
        q = HandRaiseQueue()
        q.push(1)
        q.push(2)
        q.push(3)
        assert len(q) == 3
        assert q.peek_head() == 1

    def test_push_duplicate_noop(self):
        q = HandRaiseQueue()
        q.push(1)
        q.push(1)
        assert len(q) == 1

    def test_pop_head_fifo_order(self):
        q = HandRaiseQueue()
        q.push(10)
        q.push(20)
        q.push(30)
        assert q.pop_head() == 10
        assert q.pop_head() == 20
        assert q.pop_head() == 30
        assert q.pop_head() is None

    def test_remove_mid_queue(self):
        q = HandRaiseQueue()
        q.push(1)
        q.push(2)
        q.push(3)
        q.remove(2)
        assert len(q) == 2
        assert q.to_list() == [1, 3]

    def test_remove_nonexistent_ignored(self):
        q = HandRaiseQueue()
        q.push(1)
        q.remove(99)  # no-op
        assert len(q) == 1

    def test_peek_head_does_not_remove(self):
        q = HandRaiseQueue()
        q.push(5)
        assert q.peek_head() == 5
        assert len(q) == 1

    def test_position_of(self):
        q = HandRaiseQueue()
        q.push(100)
        q.push(200)
        q.push(300)
        assert q.position_of(100) == 1
        assert q.position_of(200) == 2
        assert q.position_of(300) == 3
        assert q.position_of(999) == 0

    def test_clear(self):
        q = HandRaiseQueue()
        q.push(1)
        q.push(2)
        q.clear()
        assert len(q) == 0
        assert q.peek_head() is None

    def test_contains(self):
        q = HandRaiseQueue()
        q.push(42)
        assert 42 in q
        assert 99 not in q

    def test_empty_queue_pop_returns_none(self):
        q = HandRaiseQueue()
        assert q.pop_head() is None
