from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.settings import AgentPhases
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge


class WorkflowSteps(Protocol):
    """What `runs` needs done in a repository by the workflow.

    Every method but `run_git`, `workflow_digests` and `agent_phases` raises `ValueError`, its message the workflow's
    refusal, for an input the workflow refuses before anything runs. Every method but `run_git`, `check`,
    `set_card_status`, `workflow_digests` and `agent_phases` raises `WorkflowStepError`, its message the workflow's,
    when a step failed; `check` answers a checker that could not run with the verdict `broken` instead, and
    `set_card_status` raises `CardStatusError`, its message the board's, when a board call failed. `workflow_digests`
    and `agent_phases` run no step: their only refusal is `InvalidWorkflowError`.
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

    def verify_suite(
        self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool, stop: StopSignal | None = None,
    ) -> SuiteVerdict:
        """Judge the verification suite `commands` in `worktree`.

        An empty suite is `missing`, nothing run, unless `allow_no_verification`, when it is `verified`. Otherwise the
        commands run in order, stopping at the first that fails: `verified` when all pass, else `failed` with why. A
        `stop` that was requested while the suite waited for a machine slot is `stopped` with why, nothing run.
        `ValueError` for a refused input (a `worktree` that is not an existing absolute folder, malformed commands);
        `WorkflowStepError` when a command cannot start.
        """
        ...

    def check(self, worktree: Path, checks: CheckConfig) -> CheckVerdict:
        """Run the checker commands `checks.commands` once, in order, in `worktree`, fingerprinting `unlit.toml` and
        `checks.protected`; nothing is written. `checks.max_fixes` plays no part.

        `clean` with the check's report, handed back as the workflow made it, when every command ran and the report
        says it is clean; `findings` with that report when every command ran and it is not; `broken` with no report and
        the message naming the command and why when a command could not start, printed no findings document, or exited
        non-zero with no finding: no later command ran. `ValueError`, its message the workflow's refusal, when `worktree`
        is not an existing absolute folder, every command is blank, or the commands or `checks.protected` are malformed:
        nothing ran. Never `WorkflowStepError`; any other exception propagates.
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

    def workflow_digests(self, max_fixes: int | None, task_edits: Mapping[str, object] | None) -> Mapping[str, str]:
        """The digest of every workflow a run with these settings walks, by name: `task`, `integrate`, and `repair`
        when `max_fixes` is not `None`. Raises `InvalidWorkflowError`, carrying the `(key, message)` problems in order,
        when `task_edits` is refused."""
        ...

    def agent_phases(self) -> AgentPhases:
        """The agent phases of the bundled workflows: `task` what a `task` run and a story run dispatch, `milestone`
        what a milestone or board run dispatches. Raises `InvalidWorkflowError`, carrying the `(key, message)`
        problems in order, when the workflow refuses to describe them."""
        ...
