from collections.abc import Iterable, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.integration_order import integration_branch, merge_order
from unlit.modules.runs.application.logic.merged_base import resolver_context
from unlit.modules.runs.application.logic.milestone_integration import (
    final_verification_failure,
    integrate_resolver_detail,
    integrate_story,
    integrate_subtask,
    missing_story_tips_detail,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import UnfinishedMergeError
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID, IntegrateEscalation, IntegrateSuccess


class IntegrationService:
    """Folds every story tip of a milestone into one integration branch through the workflow, handing a conflicting tip
    to the `integrate` resolver under the story `integrate`, and verifies the integrated branch once."""

    def __init__(self, steps: WorkflowSteps, walker: SubtaskWalker, records: RunRecords) -> None:
        self._steps = steps
        self._walker = walker
        self._records = records

    def integrate(
        self,
        stories: Iterable[StoryPlan],
        *,
        repo_dir: Path,
        base_branch: str,
        branch_prefix: str,
        commands: Sequence[str],
        allow_no_verification: bool,
        stop: StopSignal | None = None,
    ) -> IntegrateSuccess | IntegrateEscalation:
        """Merge each story's tip into `<branch_prefix>-integrate`, in its worktree under `repo_dir`, in `merge_order`,
        then verify the branch once, and answer the outcome; a stop on the way is an `IntegrateEscalation`, never an
        exception.

        `repo_dir` relative raises `ValueError` before any step; `stories` is read once, and a story with no subtasks
        is left out. A story tip that does not exist escalates before anything is merged, naming the first such story
        in merge order and every missing tip. A merge already in progress in the worktree escalates naming its story,
        with the workflow's message, nothing walked. A conflicting tip is walked through the `integrate` resolver under
        the story `integrate` (recorded `started` once per call, before the first walk) and a subtask named for the
        conflicting story (recorded before each walk); a walk that does not end `done` escalates naming the story and
        the unmerged files. The suite is verified once after the last tip, even when nothing was merged; a `missing` or
        `failed` verdict escalates naming no story. Every escalation after the story `integrate` was recorded
        re-records it `escalated` first; a success re-records it `done`. Any other error a step raises propagates
        untouched, nothing walked after it. The base branch and the story branches are never written and nothing is
        pushed: every git write is `merge_tip`'s or the resolver's. Every resolver walk is given `stop`, so aborting it
        kills the resolver's agent and the walk's `asyncio.CancelledError` propagates.
        """
        branch = integration_branch(branch_prefix)
        worktree = worktree_for(repo_dir, branch)
        suite = tuple(commands)
        recorded = False
        merged: list[str] = []
        resolved: list[str] = []
        order = merge_order(stories, branch_prefix, base_branch)
        missing = [(story, tip) for story, tip in order if not self._steps.ref_exists(repo_dir, tip)]
        if missing:
            detail = missing_story_tips_detail(branch, [tip for _, tip in missing], repo_dir)
            return IntegrateEscalation(missing[0][0].id, (), detail)
        for story, tip in order:
            try:
                merge = self._steps.merge_tip(repo_dir, worktree, branch, base_branch, tip)
            except UnfinishedMergeError as error:
                return self._escalate(IntegrateEscalation(story.id, (), str(error)), branch, recorded)
            if merge.conflict:
                if not recorded:
                    self._records.record_story(integrate_story(branch))
                    recorded = True
                subtask = integrate_subtask(story.id, branch, base_branch, worktree)
                self._records.record_subtask(INTEGRATE_STORY_ID, subtask)
                end = self._walker.walk_integrate(
                    story_id=INTEGRATE_STORY_ID, subtask=subtask, repo_dir=repo_dir, commands=suite,
                    extra_context=resolver_context(tip, merge.files, suite, allow_no_verification), stop=stop,
                    resume_from=None,
                )
                if end.status != "done":
                    detail = integrate_resolver_detail(tip, branch, worktree, end)
                    return self._escalate(IntegrateEscalation(story.id, merge.files, detail), branch, recorded)
                resolved.append(story.id)
            merged.append(story.id)
        failure = final_verification_failure(worktree, self._steps.verify_suite(worktree, suite, allow_no_verification))
        if failure is not None:
            return self._escalate(IntegrateEscalation(None, (), failure), branch, recorded)
        if recorded:
            self._records.record_story(integrate_story(branch, "done"))
        return IntegrateSuccess(branch, worktree, tuple(merged), tuple(resolved))

    def _escalate(self, escalation: IntegrateEscalation, branch: str, recorded: bool) -> IntegrateEscalation:
        if recorded:
            self._records.record_story(integrate_story(branch, "escalated"))
        return escalation
