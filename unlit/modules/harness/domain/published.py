from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Spawned:
    """A child process that exists but has not started its body.

    `pid` is the child's process id. `go` lets it run its body; `abort` closes its pipe without the go byte, and the
    child exits without running its body. The caller calls exactly one of the two, once.
    """

    pid: int
    go: Callable[[], None]
    abort: Callable[[], None]
