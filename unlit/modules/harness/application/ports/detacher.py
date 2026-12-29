from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.harness.domain.published import Spawned


class Detacher(Protocol):
    def spawn(self, body: Callable[[], None], log: Path) -> Spawned:
        """A child process in its own session that has not run `body` yet; its stdin is `/dev/null`, its stdout and
        stderr are appended to `log`, which must exist. It runs `body` on `go` and nothing on `abort`. Its
        `warning` is set when the child may end with the session that started it.

        The caller makes sure no sqlite connection and no heartbeat thread is alive when it calls this. A failed fork
        raises its `OSError`.
        """
        ...
