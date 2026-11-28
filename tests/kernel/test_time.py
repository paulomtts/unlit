from datetime import UTC, datetime

from unlit.kernel.time import Clock


class _Fixed:
    def now(self) -> datetime:
        return datetime(2026, 11, 28, 20, 10, 15, tzinfo=UTC)


class _Silent:
    def later(self) -> datetime:
        return datetime(2026, 11, 28, tzinfo=UTC)


def test_an_object_that_tells_the_time_is_a_clock():
    assert isinstance(_Fixed(), Clock)


def test_an_object_without_now_is_not_a_clock():
    assert not isinstance(_Silent(), Clock)
