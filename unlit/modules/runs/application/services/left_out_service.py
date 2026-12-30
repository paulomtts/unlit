from collections.abc import Mapping
from pathlib import Path

from unlit.modules.runs.application.logic.left_out import finished_rows, left_out, left_out_elsewhere
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.integration import LeftOut


class LeftOutService:
    """Judges, from git and not from the plan, whether the integration branch of the run `run_id` of the milestone
    `milestone_id` holds every card that run finished, and every other finished card of the stories it integrates. It
    writes nothing."""

    def __init__(
        self, steps: WorkflowSteps, records: RunRecords, board: RunsBoard, run_id: str, milestone_id: str,
    ) -> None:
        self._steps = steps
        self._records = records
        self._board = board
        self._run_id = run_id
        self._milestone_id = milestone_id

    def judge(self, repo_dir: Path, branch: str, tips: Mapping[str, str]) -> LeftOut:
        """The finished work the local branch `branch` of the repository at `repo_dir` does not hold, as `left_out` tells
        it for the cards the run finished, then as `left_out_elsewhere` tells it for the other finished cards of the board,
        `tips` mapping each integrated story to its tip.

        One `git for-each-ref` lists the local branches `branch` does not hold, so a deleted branch is no evidence;
        when `tips` is empty one lookup first asks whether `branch` exists, and without it no branch is held. The
        board is read only when the branch of a card the run finished, or a card's branch under the run's prefix, is
        listed. A git that cannot answer is itself one of `missing`. A `BoardError` and a `WorkflowStepError`
        propagate.
        """
        held = bool(tips) or self._steps.ref_exists(repo_dir, f"refs/heads/{branch}")
        unmerged = ("--no-merged", f"refs/heads/{branch}") if held else ()
        listing = self._steps.run_git(repo_dir, ("for-each-ref", "--format=%(refname)", *unmerged, "refs/heads/"))
        if listing is None:
            return LeftOut((f"git could not list the branches {branch} does not hold; resume the run to ask again",))
        run = self._records.load_run(self._run_id)
        listed = {line.removeprefix("refs/heads/") for line in listing.splitlines()}
        if run is None:
            return LeftOut()
        rows = finished_rows(run, listed)
        if not rows and not any(name.startswith(f"{run.branch_prefix}/task-") for name in listed):
            return LeftOut()
        root = self._board.tree(self._milestone_id, repo_dir=repo_dir)
        found = left_out(rows, root, tips, branch, self._run_id)
        told = {row.branch for _, row in rows}
        others = left_out_elsewhere(root, listed, told, tips, branch, run)
        return LeftOut((*found.missing, *others.missing), (*found.warnings, *others.warnings))
