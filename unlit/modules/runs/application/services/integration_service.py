from collections.abc import Iterable, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.gate_context import gate_context
from unlit.modules.runs.application.logic.integration_order import integration_branch, merge_order
from unlit.modules.runs.application.logic.merged_base import resolver_context
from unlit.modules.runs.application.logic.milestone_integration import (
    check_broken_detail,
    check_repair_detail,
    check_subtask,
    final_verification_failure,
    integrate_resolver_detail,
    integrate_story,
    integrate_subtask,
    missing_story_tips_detail,
)
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.application.services.left_out_service import LeftOutService
from unlit.modules.runs.application.services.lost_branch_service import LostBranchService
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import UnfinishedMergeError
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID, IntegrateEscalation, IntegrateSuccess
from unlit.modules.runs.domain.models import CheckConfig, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint


class IntegrationService:
    """Folds every story tip of a milestone into one integration branch through the workflow, handing a conflicting tip
    to the `integrate` resolver under the story `integrate`; when a checker is configured, checks the integrated branch
    and hands its findings to the fixer; then verifies the integrated branch once. With `left_out` given, it first
    refuses to join into a branch that holds work a person took out, and to go on while a card the run finished is in no
    merged tip. With `lost` given, a missing tip is told with what to do about it."""

    def __init__(
        self, steps: WorkflowSteps, walker: SubtaskWalker, records: RunRecords, left_out: LeftOutService | None = None,
        lost: LostBranchService | None = None,
    ) -> None:
        self._steps = steps
        self._walker = walker
        self._records = records
        self._left_out = left_out
        self._lost = lost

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
        checks: CheckConfig | None = None,
        repair_from: RunCheckpoint | None = None,
        warnings: list[str] | None = None,
    ) -> IntegrateSuccess | IntegrateEscalation:
        """Merge each story's tip into `<branch_prefix>-integrate`, in its worktree under `repo_dir`, in `merge_order`,
        check the branch when `checks` is given, then verify it once, and answer the outcome; a stop on the way is an
        `IntegrateEscalation`, never an exception.

        `repo_dir` relative raises `ValueError` before any step; `stories` is read once, and a story with no subtasks
        is left out. A story tip that does not exist escalates before anything is merged, naming the first such story
        in merge order and every missing tip, then the `ways_out` of `lost` for them, when the service was given one.
        A merge already in progress in the worktree escalates naming its story,
        with the workflow's message, nothing walked. A conflicting tip is walked through the `integrate` resolver under
        the story `integrate` and a subtask named for the conflicting story (recorded before each walk); a walk that
        does not end `done` escalates naming the story and the unmerged files.

        Before the first merge, `left_out`, when the service was given one, is asked whether the integration branch holds
        work a person took out (`LeftOutService.taken_out`): its text escalates naming no story and no files, nothing
        merged, recorded or changed. A `repair_from` of an integration branch that no longer exists is not read: the
        subtask `check` is recorded `canceled` and the branch joined now is checked afresh.

        With every tip merged, `left_out` judges the integration branch when the service was given one. Finished work of a
        card in play that the branch does not hold escalates with the texts of `missing` joined by `; `, naming no story
        and no files, nothing checked or verified; the next resume merges and judges again. Its `warnings` are
        added to the list `warnings`, when one is given, and then, when none is missing, the texts of `still_joined`.

        With `checks` given, every tip merged and no `repair_from`, the worktree is checked once with `checks`, before
        the final verification; with `checks` `None` no check is made and `repair_from` is not read. A worktree holding
        work no commit holds is a `broken` verdict. A `clean` verdict records and walks nothing. A `broken`
        verdict escalates naming no story and no files, with `check_broken_detail`'s text, nothing verified. A
        `findings` verdict records the subtask `check` under the story `integrate` and walks it through the `repair`
        workflow, given the suite as a tuple, `stop`, and the binding keys `check` (the verdict's report),
        `suite_cmds`, `allow_no_verification`, `caller_provided` and `provided_verification`, in that order; a repair
        that does not end `done` escalates naming no story and no files, with `check_repair_detail`'s text, nothing
        verified; one that ends `done` goes on to the final verification. With `checks` and `repair_from`, a saved
        checkpoint of that repair walk from an earlier life of the run, no check is made: the subtask `check` is
        recorded and its walk resumed from `repair_from`, given the same suite, `stop` and binding keys but `check`, so
        the walk keeps the report and the fingerprint its first check took; it ends as a fresh repair does.

        The story `integrate` is recorded `started` at most once per call, before the first walk, resolver or repair.
        The suite is verified once after the last tip and the check, even when nothing was merged; a `missing` or
        `failed` verdict escalates naming no story, and so does a stop requested while the suite waits for a slot,
        nothing run. Every escalation after the story `integrate` was recorded
        re-records it `escalated` first; a success re-records it `done`. Any other error a step raises propagates
        untouched, nothing walked or verified after it and the story not re-recorded: a `ValueError` from the check,
        a `SubtaskWalkError` or `RecordsRefusedError` from a walk among them. The base branch and the story branches
        are never written and nothing is pushed: every git write is `merge_tip`'s, the resolver's or the fixer's.
        Every resolver and repair walk is given `stop`, so aborting it kills the walk's agent and the walk's
        `asyncio.CancelledError` propagates.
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
            ways = [] if self._lost is None else self._lost.ways_out(repo_dir, [tip for _, tip in missing])
            return IntegrateEscalation(missing[0][0].id, (), "; ".join([detail, *ways]))
        held = None if self._left_out is None else self._left_out.taken_out(
            repo_dir, branch, base_branch, [tip for _, tip in order],
            {subtask_branch(branch_prefix, subtask) for story, _ in order for subtask in story.subtasks},
        )
        if held is not None:
            return IntegrateEscalation(None, (), held)
        if repair_from is not None and not self._steps.ref_exists(repo_dir, f"refs/heads/{branch}"):
            closed = check_subtask(branch, base_branch, worktree).model_copy(update={"status": "canceled"})
            self._records.record_subtask(INTEGRATE_STORY_ID, closed)
            repair_from = None
        for story, tip in order:
            try:
                merge = self._steps.merge_tip(repo_dir, worktree, branch, base_branch, tip)
            except UnfinishedMergeError as error:
                return self._escalate(IntegrateEscalation(story.id, (), str(error)), branch, recorded)
            if merge.conflict:
                subtask = integrate_subtask(story.id, branch, base_branch, worktree)
                recorded = self._record_walked(branch, recorded, subtask)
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
        if self._left_out is not None:
            judged = self._left_out.judge(repo_dir, branch, {story.id: tip for story, tip in order})
            if warnings is not None:
                warnings.extend(judged.warnings)
            if judged.missing:
                return self._escalate(IntegrateEscalation(None, (), "; ".join(judged.missing)), branch, recorded)
            if warnings is not None:
                warnings.extend(self._left_out.still_joined(repo_dir, branch))
        if checks is not None and repair_from is not None:
            subtask = check_subtask(branch, base_branch, worktree)
            recorded = self._record_walked(branch, recorded, subtask)
            end = self._walker.walk_repair(
                story_id=INTEGRATE_STORY_ID, subtask=subtask, repo_dir=repo_dir, commands=suite,
                extra_context=gate_context(suite, allow_no_verification), stop=stop, resume_from=repair_from,
            )
            if end.status != "done":
                detail = check_repair_detail(branch, worktree, end)
                return self._escalate(IntegrateEscalation(None, (), detail), branch, recorded)
        elif checks is not None:
            verdict = self._steps.check(worktree, checks)
            if verdict.kind == "broken":
                detail = check_broken_detail(worktree, verdict.detail)
                return self._escalate(IntegrateEscalation(None, (), detail), branch, recorded)
            if verdict.kind == "findings":
                subtask = check_subtask(branch, base_branch, worktree)
                recorded = self._record_walked(branch, recorded, subtask)
                end = self._walker.walk_repair(
                    story_id=INTEGRATE_STORY_ID, subtask=subtask, repo_dir=repo_dir, commands=suite,
                    extra_context={"check": verdict.report, **gate_context(suite, allow_no_verification)}, stop=stop,
                    resume_from=None,
                )
                if end.status != "done":
                    detail = check_repair_detail(branch, worktree, end)
                    return self._escalate(IntegrateEscalation(None, (), detail), branch, recorded)
        failure = final_verification_failure(worktree, self._steps.verify_suite(worktree, suite, allow_no_verification, stop))
        if failure is not None:
            return self._escalate(IntegrateEscalation(None, (), failure), branch, recorded)
        if recorded:
            self._records.record_story(integrate_story(branch, "done"))
        return IntegrateSuccess(branch, worktree, tuple(merged), tuple(resolved))

    def _record_walked(self, branch: str, recorded: bool, subtask: SubtaskRun) -> bool:
        if not recorded:
            self._records.record_story(integrate_story(branch))
        self._records.record_subtask(INTEGRATE_STORY_ID, subtask)
        return True

    def _escalate(self, escalation: IntegrateEscalation, branch: str, recorded: bool) -> IntegrateEscalation:
        if recorded:
            self._records.record_story(integrate_story(branch, "escalated"))
        return escalation
