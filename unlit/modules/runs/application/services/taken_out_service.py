from collections.abc import Sequence
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.taken_out import (
    aside_ref,
    joined_commits,
    merged_name,
    taken_out,
    work_refs,
)
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import WorkflowStepError
from unlit.modules.runs.domain.integration import JoinedCommit, TakenOut


class TakenOutService:
    """Keeps an integration branch from holding a card's work no story's tip holds any more, judged from git."""

    def __init__(self, steps: WorkflowSteps, clock: Clock) -> None:
        self._steps = steps
        self._clock = clock

    def set_aside(
        self, repo_dir: Path, worktree: Path, branch: str, base_branch: str, branch_prefix: str, tips: Sequence[str],
    ) -> TakenOut | None:
        """Cut `branch`, checked out at `worktree` of the repository at `repo_dir`, again just before the first merge of
        a card's work under `branch_prefix` that neither one of `tips` nor the base holds, and tell what it held.

        `None`, with nothing written, when `branch` does not exist or holds no such work, or when a merge is in progress
        in `worktree` and there are tips to merge. What `branch` held before that work stays, a conflict settled by hand
        included, and the whole of it is kept under `ref`. It is not cut, `ref` is `None` and `commits` says why, when a
        later commit is not one the merges of `tips` make again (a commit of its own, a merge of anything but a card, a
        merge whose conflict was settled) or `worktree` holds what no commit holds. A merge of the work itself is no
        reason, whoever settled its conflict. A git that cannot answer or write raises `WorkflowStepError`.
        """
        if not self._steps.ref_exists(repo_dir, f"refs/heads/{branch}"):
            return None
        bases = [ref for ref in (base_branch, f"origin/{base_branch}") if self._steps.ref_exists(repo_dir, ref)]
        if not bases and not tips:
            return None
        found = self._found(repo_dir, branch, branch_prefix, [*bases, *tips])
        if found is None:
            return None
        works, commits, cut = found
        self._steps.ensure_worktree(branch, base_branch, worktree, repo_dir)
        merging = self._steps.run_git(worktree, ("rev-parse", "--verify", "--quiet", "MERGE_HEAD")) is not None
        if merging and tips:
            return None
        head = self._git(worktree, "symbolic-ref", "HEAD").strip()
        if merging or head != f"refs/heads/{branch}" or self._git(worktree, "status", "--porcelain", "--untracked-files=no"):
            commits = (*commits, f"what {worktree} holds and no commit of {branch} does")
        branches = tuple(merged_name(work) for work in works)
        if commits:
            return TakenOut(branches, cut, commits=commits)
        tip = self._git(worktree, "rev-parse", "HEAD").strip()
        ref = aside_ref(branch, tip, self._clock.now())
        self._git(worktree, "update-ref", ref, tip)
        self._git(worktree, "reset", "-q", "--keep", cut)
        return TakenOut(branches, cut, ref)

    def _found(
        self, repo: Path, branch: str, branch_prefix: str, held: Sequence[str],
    ) -> tuple[list[JoinedCommit], tuple[str, ...], str] | None:
        ref = f"refs/heads/{branch}"
        unheld = set(self._git(repo, "rev-list", ref, "--not", *held, "--").split())
        others = set(self._git(repo, "rev-list", ref, "--not", *held, *work_refs(branch_prefix), "--").split())
        log = self._git(repo, "log", "--first-parent", "--reverse", "--format=%H %P%x09%s", ref, "--not", *held, "--")
        works, later = taken_out(joined_commits(log), unheld, others, branch_prefix)
        if not works or not works[0].parents:
            return None
        lost = tuple(
            f"{commit.sha[:8]} ({commit.subject})" for commit in later
            if commit not in works and not self._made_again(repo, commit, unheld)
        )
        return works, lost, works[0].parents[0]

    def _made_again(self, repo: Path, commit: JoinedCommit, unheld: set[str]) -> bool:
        if len(commit.parents) < 2 or any(sha in unheld for sha in commit.parents[1:]):
            return False
        return self._steps.run_git(repo, ("show", "--remerge-diff", "--format=", commit.sha)) == ""

    def _git(self, folder: Path, *argv: str) -> str:
        answer = self._steps.run_git(folder, argv)
        if answer is None:
            raise WorkflowStepError(f"git {argv[0]} failed in {folder} while it looked for work taken out of the run")
        return answer
