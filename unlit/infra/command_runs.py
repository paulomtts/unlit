import subprocess
from collections.abc import Sequence


class CommandRuns:
    """Runs a program on this machine to its end and hands back what it printed."""

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> tuple[int, str, str]:
        """Run `argv[0]` with the rest of `argv` as its arguments, no shell, its environment this process's, its stdout
        and stderr captured, each decoded as UTF-8 with undecodable bytes kept as surrogate escapes (so `.encode("utf-8",
        errors="surrogateescape")` gives the bytes back), and return `(exit_code, stdout, stderr)`. Every `OSError` starting the program
        (`FileNotFoundError` for a missing one, `PermissionError` for one that may not be run) propagates as it is. With a
        `timeout`, a program still running after that many seconds is killed and `subprocess.TimeoutExpired` raised."""
        completed = subprocess.run(list(argv), capture_output=True, timeout=timeout)
        return completed.returncode, _decoded(completed.stdout), _decoded(completed.stderr)


def _decoded(data: bytes) -> str:
    return data.decode("utf-8", errors="surrogateescape")
