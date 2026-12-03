"""The record of a finished command."""

import signal
from dataclasses import dataclass

TIMED_OUT_EXIT_CODE = -signal.SIGKILL
"""The exit code of a command killed because it ran past its timeout: a kill by `SIGKILL`."""


@dataclass(frozen=True)
class CommandResult:
    """A command that ran to its end: its exit code and its captured streams.

    Equal by value and immutable. A non-zero `exit_code` is a value, never an error.
    """

    exit_code: int
    stdout: str
    stderr: str

    @classmethod
    def timed_out(cls, seconds: float, stdout: str, stderr: str) -> "CommandResult":
        """A command killed, with everything it started, after `seconds`: exit code `TIMED_OUT_EXIT_CODE`, `stdout` as
        given, and `stderr` followed by the line `unlit: timed out after <seconds:g>s; the command and what it started
        were killed`, on a line of its own."""
        separator = "\n" if stderr and not stderr.endswith("\n") else ""
        notice = f"unlit: timed out after {seconds:g}s; the command and what it started were killed\n"
        return cls(TIMED_OUT_EXIT_CODE, stdout, stderr + separator + notice)
