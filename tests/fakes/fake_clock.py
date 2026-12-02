from datetime import datetime


class FakeClock:
    """A clock that always reads `now`; `reads` counts the `now()` calls."""

    def __init__(self, now: datetime) -> None:
        self._now = now
        self.reads = 0

    def now(self) -> datetime:
        self.reads += 1
        return self._now
