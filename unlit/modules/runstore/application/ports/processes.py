from typing import Protocol


class Processes(Protocol):
    def host(self) -> str:
        """This machine's host name."""
        ...

    def alive(self, pid: int) -> bool:
        """Whether process `pid` exists on this machine."""
        ...

    def pid(self) -> int:
        """This process's pid."""
        ...
