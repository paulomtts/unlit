import random
import sqlite3
import time
from collections.abc import Callable

from unlit.infra.sql.transactions import is_busy
from unlit.modules.runstore.domain.errors import RETRY_ATTEMPTS, RETRY_DEADLINE_SECONDS, StoreBusyError

RETRY_FIRST_PAUSE = 0.1
"""The base, in seconds, of the pause before the first retry of a busy write; each later base doubles."""

RETRY_PAUSE_CAP = 2.0
"""The largest base pause, in seconds, between two tries of a busy write."""


class BusyRetry:
    """Runs a write job, re-running the whole job while SQLite reports the database busy or locked.

    `monotonic` is the clock, `sleep` takes each pause and `rng` draws its jitter in `[0, 1)`; `attempts` and
    `deadline_seconds` are the budget, `first_pause` and `pause_cap` the backoff. The defaults are the production
    budget. `run` opens and rolls back no transaction: the job does (under `immediate`, a raise rolls back), so a job
    must be re-runnable: no hidden state, and no side effect outside the database before its commit.
    """

    def __init__(
        self,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], object] = time.sleep,
        rng: Callable[[], float] = random.random,
        attempts: int = RETRY_ATTEMPTS,
        deadline_seconds: float = RETRY_DEADLINE_SECONDS,
        first_pause: float = RETRY_FIRST_PAUSE,
        pause_cap: float = RETRY_PAUSE_CAP,
    ) -> None:
        self._monotonic = monotonic
        self._sleep = sleep
        self._rng = rng
        self._attempts = attempts
        self._deadline_seconds = deadline_seconds
        self._first_pause = first_pause
        self._pause_cap = pause_cap

    def run[T](self, job: Callable[[], T], *, operation: str) -> T:
        """`job()`'s value, returned as it is, after as many tries as the budget allows.

        Only a `sqlite3.OperationalError` that `is_busy` is retried. After a busy try, once the job has been called
        `attempts` times or `deadline_seconds` have passed since the first call began, `StoreBusyError` naming
        `operation`, the tries, the seconds passed and this budget is raised from that last busy error, without a
        pause. Otherwise the k-th retry waits `min(first_pause * 2 ** (k - 1), pause_cap)` times `0.5 + 0.5 * rng()`,
        clamped to the time left; `rng` is drawn only for a pause. Anything else, every `BaseException` included (one
        raised by `sleep` too), propagates from the call that raised it as the same object, with nothing chained.
        """
        start = self._monotonic()
        tries = 0
        while True:
            tries += 1
            try:
                return job()
            except sqlite3.OperationalError as error:
                if not is_busy(error):
                    raise
                elapsed = self._monotonic() - start
                if tries >= self._attempts or elapsed >= self._deadline_seconds:
                    raise StoreBusyError(
                        operation,
                        tries,
                        elapsed,
                        budget_attempts=self._attempts,
                        budget_seconds=self._deadline_seconds,
                    ) from error
                base = min(self._first_pause * 2 ** (tries - 1), self._pause_cap)
                pause = base * (0.5 + 0.5 * self._rng())
                self._sleep(max(0.0, min(pause, self._deadline_seconds - elapsed)))
