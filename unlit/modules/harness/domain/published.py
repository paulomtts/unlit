from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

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
    child exits without running its body. The caller calls exactly one of the two, once.
    """

    pid: int
    go: Callable[[], None]
    abort: Callable[[], None]
