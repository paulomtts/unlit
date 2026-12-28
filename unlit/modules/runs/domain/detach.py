from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RunFiles:
    """A detached run's files: `log`, which exists, and `report`, named and not yet written. Equal by value."""

    log: Path
    report: Path


@dataclass(frozen=True)
class Child:
    """A child process that exists and has not run its body: `pid` is its process id; the caller calls exactly one of
    `go` (run the body) and `abort` (exit without running it), once. `warning` says why the child may end with the
    session that started it, and is `None` when it does not. Equal by value."""

    pid: int
    go: Callable[[], None]
    abort: Callable[[], None]
    warning: str | None = None
