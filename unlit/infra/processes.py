import os
import socket


class LocalProcesses:
    """This machine's processes: its host name, this process's pid, and whether a pid exists here."""

    def host(self) -> str:
        """This machine's host name, as `socket.gethostname()` gives it."""
        return socket.gethostname()

    def pid(self) -> int:
        """This process's pid."""
        return os.getpid()

    def alive(self, pid: int) -> bool:
        """Whether process `pid` exists on this machine; no signal is sent.

        A non-positive pid is never alive and is not probed: `os.kill(0, 0)` would reach this process's own group and
        succeed. Otherwise `os.kill(pid, 0)`: no error, or `PermissionError` (the process exists, owned by someone
        else), is alive; `ProcessLookupError` is not. Any other `OSError` propagates.
        """
        if pid <= 0:
            return False
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
