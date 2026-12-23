from pathlib import Path

from unlit.modules.runs.application.logic.card_branch import (
    holds_other_work,
    is_stack_branch,
    lacks_base,
    stacked_under,
)
from unlit.modules.runs.application.logic.cut_ref import cut_ref, origin_of
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import CardBranchError, WorkflowStepError


class CardBranchService:
    """Judges whether a card's existing branch fits the base a run names, reading git through `WorkflowSteps` and
    changing nothing."""

    def __init__(self, steps: WorkflowSteps) -> None:
        self._steps = steps

    def refuse_misfit(self, root: Path, *, branch: str, base_branch: str, worktree: Path) -> None:
        """Return when the repository at `root` has no branch `branch`, or has one a run on `base_branch` may use.

        `CardBranchError` when the branch has the tip of another stack branch on it that is on neither `<base>` nor
        `origin/<base>`, naming the nearest such branch as the base to run on; and when `base_branch` is a stack branch
        the branch does not hold. Any other base may have moved since the branch was cut. `WorkflowStepError` when git
        cannot list the branches or count their commits.
        """
        ref = f"refs/heads/{branch}"
        if not self._steps.ref_exists(root, ref):
            return
        origin = origin_of(base_branch)
        fetched = self._steps.ref_exists(root, origin)
        bases = [base_branch] if self._steps.ref_exists(root, base_branch) else []
        bases += [origin] if fetched else []
        if not bases:
            return
        unmerged = tuple(word for base in bases for word in ("--no-merged", base))
        listing = self._read(root, ("for-each-ref", "--format=%(refname)", "--merged", ref, *unmerged, "refs/heads/"))
        under = stacked_under(listing, branch, base_branch)
        if under:
            counts = {name: int(self._read(root, ("rev-list", "--count", f"refs/heads/{name}..{ref}"))) for name in under}
            raise CardBranchError(holds_other_work(branch, base_branch, min(under, key=counts.__getitem__), under))
        cut = cut_ref(base_branch, fetched=fetched)
        if is_stack_branch(base_branch) and self._steps.run_git(root, ("merge-base", "--is-ancestor", cut, ref)) is None:
            raise CardBranchError(lacks_base(branch, base_branch, worktree))

    def _read(self, root: Path, argv: tuple[str, ...]) -> str:
        answered = self._steps.run_git(root, argv)
        if answered is None:
            raise WorkflowStepError(f"git {' '.join(argv)} failed in {root}")
        return answered
