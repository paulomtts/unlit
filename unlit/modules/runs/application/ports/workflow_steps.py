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

    def ref_exists(self, repo: Path, ref: str) -> bool:
        """Whether `ref` resolves in the repository at `repo` (`rev-parse --verify --quiet <ref>`), with no lock.

        `ValueError` for a relative `repo` or a blank `ref`; `WorkflowStepError` for any git failure other than git's
        exit 1, which is never read as absent.
        """
        ...

    def refresh_repository(self, repo: Path) -> bool:
        """Under the git lock of the repository at `repo`: list its remotes, fetch `origin` when it is exactly one of
        them, then prune its worktree records; whether `origin` was fetched.

        `ValueError`, its message the workflow's refusal, when `repo` is not absolute: nothing ran. `RepositoryBusyError`
        when the lock's wait ran out: no git command ran. `WorkflowStepError`, its message git's, when a command failed: no
        later command ran."""
        ...

    def set_card_status(self, repo: Path, card_id: str, status: str) -> None:
        """Write `status` on the card `card_id` of the board of the repository at `repo`, then roll it up its ancestors.

        `ValueError` when `repo` is not absolute: nothing written. `CardStatusError`, its message the board's, when a board
        call failed: writes made before it stay. Any other failure propagates."""
        ...
