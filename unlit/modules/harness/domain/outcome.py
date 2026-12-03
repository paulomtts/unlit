"""What one finished harness process is reported as."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Outcome:
    """One finished harness process, before anything classifies it.

    `argv` is what ran; `duration` is in seconds; `stdout_path` is the log the process wrote. The launcher that builds
    an `Outcome` sets `exit_code` to `None` exactly when `timed_out` is true. It holds no result payload and no log
    contents.
    """

    argv: list[str]
    exit_code: int | None
    timed_out: bool
    duration: float
    stdout_path: Path
