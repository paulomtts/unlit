from collections.abc import Sequence

from unlit.infra.command_runs import CommandRuns
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.errors import GitError


class GitCli(GitPort):
    """`GitPort` over the `git` program of this machine, found on `PATH` unless `executable` names another file."""

    def __init__(self, executable: str = "git", runs: CommandRuns | None = None) -> None:
        self._executable = executable
        self._runs = runs if runs is not None else CommandRuns()

    def run(self, argv: Sequence[str]) -> str:
        """git's stdout, untouched, when it exits 0. A non-zero exit raises `GitError` with git's stripped stderr, else
        its stripped stdout, else `no output`, and its exit code; a missing program raises
        `GitError("could not run git: <strerror>")` with exit code `None`, chained from the `FileNotFoundError`. Any other
        `OSError` starting it propagates as it is."""
        try:
            output = self._runs.run([self._executable, *argv])
        except FileNotFoundError as error:
            raise GitError(f"could not run git: {error.strerror}", argv=argv) from error
        if output.returncode != 0:
            detail = output.stderr.strip() or output.stdout.strip() or "no output"
            raise GitError(detail, argv=argv, exit_code=output.returncode)
        return output.stdout
