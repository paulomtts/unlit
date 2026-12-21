import os
from collections.abc import Mapping


class FakeProcesses:
    """`Processes` of a machine named `host`: `alive` answers only for the pids in `alive` and raises `KeyError` for any
    other, so a probe nobody expected fails the test. Without `alive`, the only pid it knows is this process's, alive.
    `pid()` is `pid` when given, else this process's pid."""

    def __init__(self, host: str, alive: Mapping[int, bool] | None = None, *, pid: int | None = None) -> None:
        self._host = host
        self._alive = dict(alive) if alive is not None else {os.getpid(): True}
        self._pid = pid

    def host(self) -> str:
        return self._host

    def alive(self, pid: int) -> bool:
        return self._alive[pid]

    def pid(self) -> int:
        return os.getpid() if self._pid is None else self._pid
