"""What one finished harness process is reported as."""

from dataclasses import dataclass
from pathlib import Path

from unlit.kernel.usage import ResourceUse


@dataclass(frozen=True)
class Outcome:
    """One finished harness process, before anything classifies it.

    `argv` is what ran; `duration` is in seconds; `stdout_path` is the log the process wrote. The launcher that builds
    an `Outcome` sets `exit_code` to `None` exactly when `timed_out` is true, and sets `usage` when the process's use
    could be measured, else `None`; when set, `usage.wall_seconds` equals `duration`. It holds no result payload and no
    log contents.
    """

    argv: list[str]
    exit_code: int | None
    timed_out: bool
    duration: float
    stdout_path: Path
    usage: ResourceUse | None = None
