import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, Protocol

from unlit.modules.harness.domain.outcome import Outcome as Outcome

LauncherMode = Literal["direct", "bwrap", "unshare", "container"]
"""How a harness process is contained: run as it is, under `bwrap`, under `unshare`, or in a container (named, not
implemented)."""

IsolationRequest = Literal["auto", "bwrap", "unshare", "none"]
"""The isolation an operator can ask for; resolving it gives the `LauncherMode` a run uses."""

ISOLATION_NONE_WARNING = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
"""The warning shown when `auto` finds neither `bwrap` nor `unshare` and the run goes uncontained."""


@dataclass(frozen=True)
class Isolation:
    """The launcher mode a run uses and the warning to show, if any."""

    mode: LauncherMode
    warning: str | None


@dataclass(frozen=True)
class Spawned:
    """A child process that exists but has not started its body.

    `pid` is the child's process id. `go` lets it run its body; `abort` closes its pipe without the go byte, and the
    child exits without running its body. The caller calls exactly one of the two, once. `warning` says why the child may
    end with the session that started it, and is `None` when it does not.
    """

    pid: int
    go: Callable[[], None]
    abort: Callable[[], None]
    warning: str | None = None


class Killable(Protocol):
    """A started process that can be asked to die."""

    def kill(self) -> None:
        """Ask the process to die. Asking a process that is already gone is not an error."""
        ...


class LaunchHandle:
    """The caller's handle on one launch: made before the launch, handed to it, and killed from any thread.

    `kill()` marks the handle killed and asks every process attached so far to die, each once per call; it swallows
    nothing a process's `kill` raises. `attach(process)` records a process the launch started; when the handle is
    already killed, that process is asked to die at once. A kill and an attach that race never leave an attached
    process unasked. Processes are asked outside the handle's lock, so a process's `kill` may read the handle.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._killed = False
        self._attached: list[Killable] = []

    @property
    def killed(self) -> bool:
        """`True` once `kill()` was called, else `False`."""
        with self._lock:
            return self._killed

    def kill(self) -> None:
        """Mark the handle killed and ask every process attached so far to die, once each."""
        with self._lock:
            self._killed = True
            attached = list(self._attached)
        for process in attached:
            process.kill()

    def attach(self, process: Killable) -> None:
        """Record `process`; when the handle is already killed, ask it to die at once."""
        with self._lock:
            self._attached.append(process)
            killed = self._killed
        if killed:
            process.kill()
