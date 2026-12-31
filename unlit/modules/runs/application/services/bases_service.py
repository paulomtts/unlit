from collections.abc import Sequence
from functools import partial
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.merged_base import (
    MERGE_HEAD,
    RESUMED_LABEL,
    bases_story,
    commit_of,
    is_already_merged,
    missing_tips_detail,
    no_resolver_detail,
    no_resume_resolver_detail,
    no_tips_message,
    not_a_commit_message,
    resolver_context,
    resolver_subtask,
    unfinished_merge_detail,
    verdict_failure,
    walk_failure,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.application.services.left_out_service import LeftOutService
from unlit.modules.runs.domain.bases import BASES_STORY_ID, BaseResult
from unlit.modules.runs.domain.errors import BaseFailed, UnfinishedMergeError, WorkflowStepError
from unlit.modules.runs.domain.stack import RootPlan

Resolver = tuple[SubtaskWalker, RunRecords, str]


class BasesService:
    """Builds a multi-blocker story's merged base branch through the workflow, handing a conflicting tip to the
    `integrate` resolver when a walker, the run's records and a story id are all given."""

    def __init__(
        self, steps: WorkflowSteps, walker: SubtaskWalker | None = None, records: RunRecords | None = None,
        left_out: LeftOutService | None = None,
    ) -> None:
        self._steps = steps
        self._walker = walker
        self._records = records
        self._left_out = left_out

    def build(
        self,
        root: RootPlan,
        tips: Sequence[str],
        *,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        story_id: str | None,
        stop: StopSignal | None,
        resume_from: object | None = None,
    ) -> BaseResult:
        """Cut `root.branch` from `tips[0]` in its worktree under `repo_dir`, merge every other tip into it in order,
        verify it once, and report what was merged.

        `tips` empty, or `repo_dir` relative, raises `ValueError` before any step. A tip that does not exist fails the
        base (`BaseFailed`, every missing tip named) before anything is cut. An existing branch or worktree is reused, `tips[0]`
        merged into it too when it has grown, unless
        the branch holds a build of a card that no tip holds: that fails the base with the text of `left_out`, when given,
        before the resolver goes on and again once it has,
        and a tip already inside the base is reported `already_merged`, so a relaunch re-merges nothing. A conflicting
        tip is walked through the `integrate` resolver under the story `bases` (recorded once per build, before the
        first walk) and the subtask `base-<story_id>` (recorded before every walk); without a resolver it fails the base
        with the merge left in progress for a person. A resolver that does not finish fails the base; one stopped
        parks it (`BaseFailed` with `stopped` true). An earlier unfinished merge fails the base. `resume_from`
        continues the resolver from that checkpoint first, before any tip is merged; its tip is the one `MERGE_HEAD`
        names, which counts as `merged` and `resolved`; of a base that does not exist any more it is not read. A suite that
        is missing or fails fails the base; `stop` is asked
        while the suite waits for a slot, and a stop there parks the base (`BaseFailed` with `stopped` true), nothing run. Any other
        error a step raises propagates untouched. Nothing is pushed; every git write is `ensure_worktree`'s or
        `merge_tip`'s.
        """
        tips = tuple(tips)
        branch = root.branch
        if not tips:
            raise ValueError(no_tips_message(branch))
        worktree = worktree_for(repo_dir, branch)
        suite = tuple(commands)
        missing = [tip for tip in tips if not self._steps.ref_exists(repo_dir, tip)]
        if missing:
            raise BaseFailed(missing_tips_detail(branch, missing, repo_dir))
        existed = self._steps.ref_exists(repo_dir, f"refs/heads/{branch}")
        resume_from = resume_from if existed else None
        self._refuse_leftover(repo_dir, branch, tips)
        self._steps.ensure_worktree(branch, tips[0], worktree, repo_dir)
        resolver = self._resolver(story_id)
        resolve = partial(
            self._resolve, branch=branch, base=tips[0], worktree=worktree, repo_dir=repo_dir, commands=suite,
            allow_no_verification=allow_no_verification, stop=stop,
        )
        merged: list[str] = []
        already_merged: list[str] = []
        resolved: list[str] = []
        story_recorded = False
        if resume_from is not None:
            if resolver is None:
                raise BaseFailed(no_resume_resolver_detail(branch, worktree))
            resumed = self._resumed_tip(worktree, tips[1:])
            _, records, _ = resolver
            records.record_story(bases_story())
            story_recorded = True
            resolve(resolver, tip=RESUMED_LABEL if resumed is None else resumed, files=(), resume_from=resume_from)
            if resumed is not None:
                resolved.append(resumed)
            self._refuse_leftover(repo_dir, branch, tips)
        grown = existed and self._steps.run_git(worktree, ("merge-base", "--is-ancestor", tips[0], "HEAD")) is None
        for tip in tips if grown else tips[1:]:
            try:
                merge = self._steps.merge_tip(repo_dir, worktree, branch, tips[0], tip)
            except UnfinishedMergeError as error:
                raise BaseFailed(unfinished_merge_detail(branch, str(error))) from error
            if merge.conflict:
                if resolver is None:
                    raise BaseFailed(no_resolver_detail(tip, branch, merge.files, worktree))
                if not story_recorded:
                    _, records, _ = resolver
                    records.record_story(bases_story())
                    story_recorded = True
                resolve(resolver, tip=tip, files=merge.files, resume_from=None)
                resolved.append(tip)
            (already_merged if is_already_merged(merge, tip, resolved) else merged).append(tip)
        failure = verdict_failure(branch, worktree, self._steps.verify_suite(worktree, suite, allow_no_verification, stop))
        if failure is not None:
            raise failure
        return BaseResult(branch, tuple(merged), tuple(already_merged), tuple(resolved))

    def _refuse_leftover(self, repo_dir: Path, branch: str, tips: Sequence[str]) -> None:
        leftover = None if self._left_out is None else self._left_out.leftover(repo_dir, branch, tips)
        if leftover is not None:
            raise BaseFailed(leftover)

    def _resolver(self, story_id: str | None) -> Resolver | None:
        if self._walker is None or self._records is None or story_id is None:
            return None
        return self._walker, self._records, story_id

    def _resumed_tip(self, worktree: Path, later_tips: Sequence[str]) -> str | None:
        head = self._steps.resolve_ref(worktree, MERGE_HEAD)
        if head is None:
            return None
        for tip in later_tips:
            sha = self._steps.resolve_ref(worktree, commit_of(tip))
            if sha is None:
                raise WorkflowStepError(not_a_commit_message(tip, worktree))
            if sha == head:
                return tip
        return None

    def _resolve(
        self,
        resolver: Resolver,
        *,
        tip: str,
        files: Sequence[str],
        resume_from: object | None,
        branch: str,
        base: str,
        worktree: Path,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        stop: StopSignal | None,
    ) -> None:
        walker, records, story_id = resolver
        subtask = resolver_subtask(story_id, branch, base, worktree)
        records.record_subtask(BASES_STORY_ID, subtask)
        end = walker.walk_integrate(
            story_id=BASES_STORY_ID, subtask=subtask, repo_dir=repo_dir, commands=commands,
            extra_context=resolver_context(tip, files, commands, allow_no_verification), stop=stop, resume_from=resume_from,
        )
        failure = walk_failure(tip, branch, worktree, end)
        if failure is not None:
            raise failure
