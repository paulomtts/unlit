from collections.abc import Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.lost_branch import lost_branch_text
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import CardNode


class LostBranchService:
    """Tells what to do about the branches of cards of the milestone `milestone_id` that no longer exist, for the run
    `run_id`. It writes nothing."""

    def __init__(self, steps: WorkflowSteps, board: RunsBoard, run_id: str, milestone_id: str | None) -> None:
        self._steps = steps
        self._board = board
        self._run_id = run_id
        self._milestone_id = milestone_id

    def ways_out(self, repo_dir: Path, branches: Sequence[str]) -> list[str]:
        """The `lost_branch_text` of each of `branches`, in order, which the caller found missing; a branch of no card of
        the milestone, and a board that cannot be read, have none."""
        root = self._milestone(repo_dir)
        if root is None:
            return []
        listing = self._steps.run_git(repo_dir, ("for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads/"))
        others = (listing or "").splitlines()
        texts = [lost_branch_text(root, branch, self._run_id, others) for branch in branches]
        return [text for text in texts if text is not None]

    def cannot_cut(self, repo_dir: Path, branch: str, base: str) -> str | None:
        """Why a card's `branch` cannot be cut from `base`, another card's branch, with what to do; `None` when either
        exists, `base` on `origin` or locally, or when `base` is no card's."""
        if any(self._steps.ref_exists(repo_dir, ref) for ref in (base, f"origin/{base}", f"refs/heads/{branch}")):
            return None
        ways = self.ways_out(repo_dir, [base])
        return f"cannot cut {branch}: {base} does not exist in {repo_dir}; {ways[0]}" if ways else None

    def _milestone(self, repo_dir: Path) -> CardNode | None:
        if self._milestone_id is None:
            return None
        try:
            return self._board.tree(self._milestone_id, repo_dir=repo_dir)
        except BoardError:
            return None
