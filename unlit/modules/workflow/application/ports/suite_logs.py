from pathlib import Path
from typing import Protocol


class SuiteLogs(Protocol):
    """The stdout log and the stderr log of a verification suite, in a folder of their own."""

    def start(self, log_dir: Path) -> None:
        """Create, or empty, both logs in the existing folder `log_dir`.

        A missing folder raises `FileNotFoundError` naming the stdout log's path; any other `OSError` propagates.
        """
        ...

    def append(self, log_dir: Path, stdout: str, stderr: str) -> None:
        """Append `stdout` to the stdout log and `stderr` to the stderr log; both are closed before this returns, so a
        process that dies later keeps what was appended. `OSError` propagates."""
        ...
