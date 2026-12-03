import subprocess
from collections.abc import Sequence
from typing import NamedTuple


class CommandOutput(NamedTuple):
    """What a finished program left behind: its exit code and its whole stdout and stderr, as text, and the argv it was
    started with (empty when the maker did not say)."""

    returncode: int
    stdout: str
    stderr: str
    argv: tuple[str, ...] = ()


class CommandRuns:
    """Runs a program on this machine to its end and hands back what it printed."""

    def run(self, argv: Sequence[str]) -> CommandOutput:
        """Run `argv[0]` with the rest of `argv` as its arguments, no shell, its environment this process's, its stdout
        and stderr captured as text. Every `OSError` starting the program (`FileNotFoundError` for a missing one,
        `PermissionError` for one that may not be run) propagates as it is."""
        completed = subprocess.run(list(argv), capture_output=True, text=True)
        return CommandOutput(completed.returncode, completed.stdout, completed.stderr, tuple(argv))
