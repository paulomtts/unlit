from collections.abc import Mapping


class FakeProcesses:
    """`Processes` of a machine named `host`: `alive` answers only for the pids it was given and raises `KeyError` for
    any other, so a probe nobody expected fails the test."""

    def __init__(self, host: str, alive: Mapping[int, bool]) -> None:
        self._host = host
        self._alive = dict(alive)

    def host(self) -> str:
        return self._host

    def alive(self, pid: int) -> bool:
        return self._alive[pid]
