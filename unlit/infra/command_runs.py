import subprocess
from collections.abc import Sequence


class CommandRuns:
    """Runs a program on this machine to its end and hands back what it printed."""

    def run(self, argv: Sequence[str]) -> tuple[int, str, str]:
        """Run `argv[0]` with the rest of `argv` as its arguments, no shell, its environment this process's, its stdout
        and stderr captured as text, and return `(exit_code, stdout, stderr)`. Every `OSError` starting the program
        (`FileNotFoundError` for a missing one, `PermissionError` for one that may not be run) propagates as it is."""
        completed = subprocess.run(list(argv), capture_output=True, text=True)
        return completed.returncode, completed.stdout, completed.stderr
