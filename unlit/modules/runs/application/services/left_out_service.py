from collections.abc import Mapping
from pathlib import Path

from unlit.modules.runs.application.logic.cut_ref import origin_of
from unlit.modules.runs.application.logic.left_out import finished_rows, left_out
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.integration import LeftOut
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun


class LeftOutService:
    """Judges, from git and not from the plan, whether the integration branch of the run `run_id` of the milestone
    `milestone_id` holds every card that run finished. It writes no more than a notice of the run it judges."""

    def __init__(
        self, steps: WorkflowSteps, records: RunRecords, board: RunsBoard, run_id: str, milestone_id: str,
    ) -> None:
        self._steps = steps
        self._records = records
        self._board = board
        self._run_id = run_id
        self._milestone_id = milestone_id

    def judge(self, repo_dir: Path, branch: str, tips: Mapping[str, str], *, resumed: bool) -> LeftOut:
        """The finished work the local branch `branch` of the repository at `repo_dir` does not hold, as `left_out` tells
        it, `tips` mapping each integrated story to its tip.

        One `git for-each-ref` lists the local branches `branch` does not hold, so a deleted branch is no evidence; when
        `tips` is empty one lookup first asks whether `branch` exists, and without it no branch is held. The board is read
        only when a finished card's branch is listed. A git that cannot answer is itself one of `missing`. A `BoardError`
        and a `WorkflowStepError` propagate.

        In a run never resumed, a card built again on a branch its story's tip already stood on is neither: the tip holds
        the card's earlier build and not the new commits, which a `warning` notice `rebuilt_under_stack` records at the
        story and the card.
        """
        held = bool(tips) or self._steps.ref_exists(repo_dir, f"refs/heads/{branch}")
        unmerged = ("--no-merged", f"refs/heads/{branch}") if held else ()
        listing = self._steps.run_git(repo_dir, ("for-each-ref", "--format=%(refname)", *unmerged, "refs/heads/"))
        if listing is None:
            return LeftOut((f"git could not list the branches {branch} does not hold; resume the run to ask again",))
        run = self._records.load_run(self._run_id)
        listed = {line.removeprefix("refs/heads/") for line in listing.splitlines()}
        rows = [] if run is None else finished_rows(run, listed)
        if not resumed:
            rows = [(story, row) for story, row in rows if not self._rebuilt(repo_dir, story, row, tips, branch)]
        if not rows:
            return LeftOut()
        return left_out(rows, self._board.tree(self._milestone_id, repo_dir=repo_dir), tips, branch, self._run_id)

    def _rebuilt(self, repo_dir: Path, story: StoryRun, row: SubtaskRun, tips: Mapping[str, str], branch: str) -> bool:
        tip = tips.get(story.card_id)
        shared = None if tip is None else self._steps.run_git(
            repo_dir, ("merge-base", f"refs/heads/{tip}", f"refs/heads/{row.branch}"),
        )
        if shared is None or any(
            self._steps.run_git(repo_dir, ("merge-base", "--is-ancestor", shared.strip(), base)) is not None
            for base in (row.base_branch, origin_of(row.base_branch))
        ):
            return False
        text = (
            f"card {row.card_id} was built again on {row.branch}, which {tip} already stood on: {branch} holds its earlier"
            f" build and not the new commits; merge {row.branch} into {branch} to take them in"
        )
        self._records.record_notice(
            "warning", {"code": "rebuilt_under_stack", "text": text}, story_id=story.card_id, card_id=row.card_id,
        )
        return True
