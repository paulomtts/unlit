from collections.abc import Callable
from pathlib import Path

from unlit.modules.harness.domain.published import Spawned


class FakeDetacher:
    """`Detacher`: every `spawn` call's `(body, log)` is kept in `spawns`; then it raises `refusal` when one is set, else
    answers a `Spawned` with `pid` and `warning` whose `go` and `abort` append `"go"` and `"abort"` to `signals`. No body ever runs."""

    def __init__(self, pid: int = 4242, refusal: Exception | None = None) -> None:
        self.pid = pid
        self.refusal = refusal
        self.warning: str | None = None
        self.spawns: list[tuple[Callable[[], None], Path]] = []
        self.signals: list[str] = []

    def spawn(self, body: Callable[[], None], log: Path) -> Spawned:
        self.spawns.append((body, log))
        if self.refusal is not None:
            raise self.refusal
        return Spawned(pid=self.pid, go=self._go, abort=self._abort, warning=self.warning)

    def _go(self) -> None:
        self.signals.append("go")

    def _abort(self) -> None:
        self.signals.append("abort")
