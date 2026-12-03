from pathlib import Path
from typing import Protocol


class WorkflowSteps(Protocol):
    """What `runs` needs done in a repository by the workflow."""

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        """Run `git -C <repo> <argv...>` once; this port knows nothing of what `argv` does.

        Returns git's whole stdout, untouched, when git exited 0, or `None` when git exited non-zero or could not
        start. Raises `ValueError`, its message the workflow's refusal, when `repo` is not absolute or `argv` is empty.
        """
        ...
