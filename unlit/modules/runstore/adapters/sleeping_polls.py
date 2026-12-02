from collections.abc import Callable

from unlit.infra.sleeper import sleep as system_sleep

POLL_SECONDS = 0.25
"""How long a stream sleeps between polls. No output line carries it."""


class SleepingPolls:
    """The pause between a stream's polls: each `wait` calls `sleep(seconds)`. Unbounded unless `max_polls` is given;
    then, once that many waits were made, `wait` returns `False` without sleeping."""

    def __init__(self, seconds: float = POLL_SECONDS, sleep: Callable[[float], None] = system_sleep, max_polls: int | None = None) -> None:
        self._seconds = seconds
        self._sleep = sleep
        self._max_polls = max_polls
        self._made = 0

    def wait(self) -> bool:
        """`False` once `max_polls` waits were made; else sleep, count the wait and return `True`."""
        if self._max_polls is not None and self._made >= self._max_polls:
            return False
        self._sleep(self._seconds)
        self._made += 1
        return True
