from datetime import datetime, timedelta


class FakeClock:
    """A clock that reads `now` until `advance` moves it forward; `reads` counts the `now()` calls."""

    def __init__(self, now: datetime) -> None:
        self._now = now
        self.reads = 0

    def now(self) -> datetime:
        self.reads += 1
        return self._now

    def advance(self, seconds: float) -> None:
        self._now += timedelta(seconds=seconds)
