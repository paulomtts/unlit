from pathlib import Path

from unlit.kernel.limits import LimitHit
from unlit.kernel.time import Clock
from unlit.modules.harness.application.logic.claude_limits import parse_limit
from unlit.modules.harness.application.ports.log_tail import LogTail


class LimitService:
    def __init__(self, log: LogTail, clock: Clock) -> None:
        self._log = log
        self._clock = clock

    def read_limit(self, path: Path) -> LimitHit | None:
        """The usage-limit hit the end of the log at `path` reports, read with `parse_limit` at the clock's `now`; `None`
        when the log reports none or cannot be read. The log is asked once; the clock is read once, and only when the
        log could be read."""
        text = self._log.tail(path)
        return None if text is None else parse_limit(text, self._clock.now())
