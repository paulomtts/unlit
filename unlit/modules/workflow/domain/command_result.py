"""The record of a finished command."""

import signal
from dataclasses import dataclass

from unlit.kernel.usage import ResourceUse

TIMED_OUT_EXIT_CODE = -signal.SIGKILL
"""The exit code of a command killed because it ran past its timeout: a kill by `SIGKILL`."""


@dataclass(frozen=True)
class CommandResult:
    """A command that ran to its end: its exit code, its captured streams and what it used.

    Equal by value, `usage` included, and immutable. A non-zero `exit_code` is a value, never an error. `usage` is the
    `ResourceUse` measured for the command, or `None` when nothing was measured.
    """

    exit_code: int
    stdout: str
    stderr: str
    usage: ResourceUse | None = None

    @classmethod
    def timed_out(
        cls, seconds: float, stdout: str, stderr: str, usage: ResourceUse | None = None
    ) -> "CommandResult":
        """A command killed, with everything it started, after `seconds`: exit code `TIMED_OUT_EXIT_CODE`, `stdout` as
        given, `stderr` followed by the line `unlit: timed out after <seconds:g>s; the command and what it started
        were killed`, on a line of its own, and `usage` exactly as given: `None` when no usage is given."""
        separator = "\n" if stderr and not stderr.endswith("\n") else ""
        notice = f"unlit: timed out after {seconds:g}s; the command and what it started were killed\n"
        return cls(TIMED_OUT_EXIT_CODE, stdout, stderr + separator + notice, usage)
