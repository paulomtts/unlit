from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge


class WorkflowSteps(Protocol):
    """What `runs` needs done in a repository by the workflow.

    Every method but `run_git` raises `ValueError`, its message the workflow's refusal, for an input the workflow
    refuses before git runs, and `WorkflowStepError`, its message the workflow's, when a step failed.
    """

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

    def resolve_ref(self, repo: Path, ref: str) -> str | None:
        """The sha `rev-parse --verify --quiet <ref>` prints in `repo`, stripped, or `None` when git exits 1.

        `ValueError` for a refused input; `WorkflowStepError` for any other git failure.
        """
        ...

    def ensure_worktree(self, branch: str, base: str, worktree: Path, repo_dir: Path) -> None:
        """Make sure `branch` is checked out in a worktree at `worktree` of the repository at `repo_dir`, a missing branch
        cut from `base`; an existing branch or worktree is reused, and `base` is never fast-forwarded.

        `ValueError` for a refused input; `WorkflowStepError` for a git failure or a lock wait that ran out.
        """
        ...

    def merge_tip(self, repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge:
        """Merge `tip` into `integration_branch`, checked out at `worktree` (made from `base_branch` when missing).

        A conflict is a `TipMerge` with `conflict` true, the merge left in progress. `UnfinishedMergeError` when a merge
        was already in progress in `worktree`: nothing ran. `ValueError` for a refused input; `WorkflowStepError` for a
        git failure or a lock wait that ran out.
        """
        ...

    def verify_suite(self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool) -> SuiteVerdict:
        """Judge the verification suite `commands` in `worktree`.

        An empty suite is `missing`, nothing run, unless `allow_no_verification`, when it is `verified`. Otherwise the
        commands run in order, stopping at the first that fails: `verified` when all pass, else `failed` with why.
        `ValueError` for a refused input (a `worktree` that is not an existing absolute folder, malformed commands);
        `WorkflowStepError` when a command cannot start.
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
