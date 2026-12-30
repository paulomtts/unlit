from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.builds_a_base_alone import builds_a_base_alone
from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.comments import (
    agent_reason,
    compose_base_failed,
    compose_done,
    compose_escalated,
)
from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable, stale_fields
from unlit.modules.runs.application.logic.in_hand_comments import (
    changed_fields,
    compose_canceled_while_running,
    compose_edited_while_running,
    compose_story_canceled_while_running,
)
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.lost_branch_service import LostBranchService
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import BaseFailed, BoardError
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

RecorderFactory = Callable[[RunRecords, str, int | None, StoryRun | None, Mapping[str, SubtaskRun]], StoryRecorderService]
"""Builds one story's recorder from its records, story id, level, story row and subtask rows, as `StoryRecorderService`
does."""


class LaneService:
    """One story's lane: it drives the story's remaining subtasks in order through `driver`, building the story's merged
    base through `bases` before its first subtask, when that one is still to be driven and its root is `merged`, and
    answers the story's tip.

    A story the plan holds no pending entry for runs no lane of its own: it answers its tip, or, when it must still
    build its merged base alone, is handed to `base_only`. Every row the lane writes and every outcome it builds go
    through one recorder per call, built by `recorders` over `records`. Every comment the lane leaves goes through
    `comments`, the run's poster, after the outcome it reports is recorded. A lane with a pending entry ends, however it
    ends, by writing again through `marks` the marks its board missed for every subtask of its story, their warnings
    last on its outcome. A checkpoint a subtask would be continued from (the plan's when resuming, else its open one) is
    not handed on when it was saved for another title or description of the subtask's card than the board shows: that
    subtask's walk starts afresh, and one `warning` notice `stale_checkpoint_dropped` naming the checkpoint's `seq`, the
    card and the differing `fields` is recorded at the card first. The lane is synchronous and takes no concurrency slot:
    the caller holds one around `run` when the lane runs work. With `lost` given, a subtask whose branch cannot be cut
    because the branch of the card before it is gone is not started. Construction does nothing.
    """

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        bases: BasesService,
        base_only: BaseOnlyLaneService,
        driver: SubtaskDriver,
        recorders: RecorderFactory,
        comments: RunCommentService,
        marks: MarkRepairService,
        lost: LostBranchService | None = None,
    ) -> None:
        self._records = records
        self._board = board
        self._bases = bases
        self._base_only = base_only
        self._driver = driver
        self._recorders = recorders
        self._comments = comments
        self._marks = marks
        self._lost = lost

    def run(
        self,
        story: StoryPlan,
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        task_digest: str,
        stop: StopSignal,
        finished: dict[str, LaneOutcome],
        watch: PlanWatchService | None = None,
    ) -> str:
        """Run the lane of `story` under `plan` and answer the branch its stack ends on.

        `plan.roots[story.id]` and, on a merged root, `plan.tips` of every blocker, in `blockers` order, are read first;
        a missing one raises `KeyError` before anything is written. A story with no entry in `plan.planned` answers
        `plan.tips[story.id]` with nothing read, written or driven, unless it must build its merged base alone: then
        `base_only` runs it, and its answer and its exceptions are this call's. Otherwise `plan.rows[story.id]` is read,
        a missing entry raising `KeyError`, and `commands` reaches every callee as a tuple.

        On a merged root the base is built from the blockers' tips before the first subtask, and only when the first
        remaining subtask is the story's first subtask, with or without a `watch`; its resolver continues from
        `plan.checkpoints[base-<story id>]` when the plan holds one, and once built, every outcome carries the root as
        its base. Otherwise no base is built and no outcome carries one, and the first remaining subtask is cut from
        the branch its planned row names. A failed base leaves the stop as it was, records the story `escalated`,
        posts the base-failed comment on the story card (the base's branch and the failure's detail), then raises
        `LaneEscalated` with no subtask, `failed_phase="base"`, the failure's detail and the comment's warnings after
        the recorder's. A base whose resolver a stop parked raises `LaneStopped` with no subtask, the stop left as it
        was and no comment posted.

        Before the base and before each subtask, a stop already triggered raises `LaneStopped` at that subtask (the
        first remaining one, for the base), nothing more built, read or driven and the stop not triggered again. Then,
        before the base, a given `watch` is asked `pick(None)`: a `False` raises `LaneStopped` at the first remaining
        subtask with the outcome `yielded` answers, nothing built, read, recorded, driven or posted and the stop not
        triggered; a `BoardError` of that pick is handled as any other error before a subtask is in hand. Before each
        subtask and before any card is read, a given `watch` is asked `pick` with the subtask's id; a lane given no
        `watch` reads nothing more, a subtask once driven is never shown to it, and a story whose merged base is built
        alone by `base_only` asks no watch. A `False` raises `LaneStopped` at that subtask with the outcome `yielded`
        answers, no phase, nothing read, recorded, driven or posted for it and the stop not triggered; a `BoardError`
        of the pick is handled as any other error in hand at that subtask. For each remaining subtask in order, its
        card and its story's card are read from `board`, the subtask is recorded `started` (the story too, on the
        first), and it is driven with `stop` as it is.
        The checkpoint handed on is `plan.checkpoints[subtask id]` on a resume (`plan.resuming`); on any other run it is
        the subtask's newest open `task` checkpoint when it was saved under `task_digest` and still holds a turn, else
        `None`. A subtask `lost` says cannot be cut from its row's base is not recorded `started` nor driven: the lane
        ends as for an `escalated` drive at the phase `worktree` with that text, its row left as planned.
        The drive's warnings are kept whatever its status. A `stopped` drive raises `LaneStopped` before the
        phase it names, the stop left as it was, no comment posted. An `escalated` drive leaves the stop as it was,
        records it `escalated`, posts the escalation comment on the subtask card (keyed by the poster's lease token, its
        phase the drive's `failed_phase` or `""`, its detail and the agent's reason), then raises `LaneEscalated` at the
        drive's phase with its detail and the comment's warnings appended. A `done` drive is recorded `done`, then its
        card and its story's card are read from `board` once more, with or without a `watch` alike and without asking
        it; `escalated` and `stopped` drives read nothing again. When the card's title or description differs from the
        read before the drive, one `warning` notice `card_edited_while_running` is recorded at the card, its `text`
        `card <card id> was edited while it was built: its <fields joined with ' and '> changed; it needs review` and
        its `fields` those that differ, title before description, a missing description reading as `""`. When the card
        read again is `canceled` or `archived`, in any case, one `warning` notice `card_canceled_while_running` is
        recorded at the card after it, its `text` `card <card id> went <status> while it was built: it was finished and
        its work is kept on branch <branch>`, its `status` the board's as printed and its `branch` the started row's.
        Then its done comment is posted on the subtask card (its branch the started row's, `(resumed at <phase>)` only
        when the walk continued from a checkpoint) and, after it and in this order, the review comment naming the
        changed fields when the card's text changed, the canceled comment naming its status, its branch and how to drop
        its work when the card is out of play, and the story-canceled comment naming the story and the branch, with no
        notice, when its story's card is `canceled` or `archived`. All of them are queued before the first is posted, so
        a run killed in between posts the rest when it is resumed; their warnings are kept for every later outcome. A
        `BoardError` of either read is one warning `could not read <card id> again after its walk: <message>`, nothing
        compared, recorded or posted for it beyond the done comment. The card stays `done` in every case, the run never
        writes over a `canceled` or `archived` status, and the lane goes on. A board refusal of any comment is one more
        warning, nothing else changed. The story card gets no comment when the lane ends `done`.

        Any other `Exception`, a comment's flush failing other than on the board included, triggers the stop for the
        story, then raises `LaneEscalated` with no phase and the detail `<type name>: <message>`, writing the planned
        row of the subtask in hand `escalated` when there is one; no comment is posted for it. A subtask is in hand until
        it is recorded `done`: after that its row is never rewritten. A `LaneEscalated` or
        `LaneStopped` is never wrapped; a `BaseException` that is not an `Exception` propagates untouched, nothing more
        written or posted, no repair run and the stop left as it was. Every lane exception raised for an error is
        chained from it.

        A lane with a pending entry ends with exactly one repair through `marks` of every subtask of the planned story,
        remaining or not, in order, under the poster's run id, once every subtask row the lane writes is written and its
        last comment posted. A lane that drove every remaining subtask runs it before the story is recorded `done`, its
        warnings kept after every other. A raised `LaneEscalated` or `LaneStopped` runs it before it leaves, after its
        rows and its comment, and only its outcome changes: its `warnings` grow by the repair's, its kind, message and
        cause kept. A repair that raises an `Exception` is one more warning, `could not repair the marks of story
        <story id>: <type name>: <message>`, the lane ending as it would have, the stop not triggered and the repair not
        run again.

        Every outcome carries the subtasks completed and the warnings kept before it, in order, and the story's planned
        level. Only a lane that drove every remaining subtask writes `finished[story.id]`, the `done` outcome, and
        answers the planned tip; every other key of `finished` is left as it was.
        """
        root_plan = plan.roots[story.id]
        planned = plan.planned.get(story.id)
        tips = [plan.tips[blocker] for blocker in root_plan.blockers] if root_plan.kind == "merged" else []
        suite = tuple(commands)
        if planned is None:
            if not builds_a_base_alone(story, root_plan):
                return plan.tips[story.id]
            return self._base_only.run(
                story, root_plan, tips, plan=plan, repo_dir=repo_dir, commands=suite,
                allow_no_verification=allow_no_verification, stop=stop, finished=finished,
            )
        story_row, subtask_rows = plan.rows[story.id]
        recorder = self._recorders(self._records, story.id, planned.level, story_row, subtask_rows)
        remaining = remaining_subtasks(planned.story)
        ids = [subtask.id for subtask in planned.story.subtasks]
        current: SubtaskPlan | None = None
        repaired = False
        try:
            try:
                if root_plan.kind == "merged" and remaining and remaining[0].id == planned.story.subtasks[0].id:
                    self._build_base(
                        recorder, story.id, root_plan, tips, remaining, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, stop=stop, watch=watch,
                    )
                for position, subtask in enumerate(remaining):
                    current = subtask
                    comments = self._run_subtask(
                        recorder, story.id, subtask, position == 0, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop, watch=watch,
                    )
                    current = None
                    recorder.add_warnings(self._comments.post_together(comments, repo_dir))
                repaired = True
                recorder.add_warnings(self._repair(story.id, ids, repo_dir))
                outcome = recorder.done()
            except (LaneEscalated, LaneStopped):
                raise
            except Exception as error:
                stop.trigger(story.id)
                raise LaneEscalated(
                    recorder.escalated(
                        None if current is None else current.id,
                        None,
                        f"{type(error).__name__}: {error}",
                        subtask_row=None if current is None else "planned",
                    )
                ) from error
        except (LaneEscalated, LaneStopped) as ended:
            if not repaired:
                ended.outcome = _warned(ended.outcome, self._repair(story.id, ids, repo_dir))
            raise
        finished[story.id] = outcome
        return planned.tip

    def _repair(self, story_id: str, subtask_ids: Sequence[str], repo_dir: Path) -> list[str]:
        try:
            return self._marks.repair(story_id, subtask_ids, repo_dir, run_id=self._comments.run_id)
        except Exception as error:
            return [f"could not repair the marks of story {story_id}: {type(error).__name__}: {error}"]

    def _build_base(
        self,
        recorder: StoryRecorderService,
        story_id: str,
        root_plan: RootPlan,
        tips: Sequence[str],
        remaining: Sequence[SubtaskPlan],
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        stop: StopSignal,
        watch: PlanWatchService | None,
    ) -> None:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(remaining[0].id, None))
        if watch is not None and not watch.pick(None):
            raise LaneStopped(recorder.yielded(remaining[0].id))
        try:
            self._bases.build(
                root_plan,
                tips,
                repo_dir=repo_dir,
                commands=commands,
                allow_no_verification=allow_no_verification,
                story_id=story_id,
                stop=stop,
                resume_from=plan.checkpoints.get(resolver_card_id(story_id)),
            )
        except BaseFailed as error:
            if error.stopped:
                raise LaneStopped(recorder.stopped(None, None)) from error
            outcome = recorder.escalated(None, "base", error.detail)
            comment = compose_base_failed(
                run_id=self._comments.run_id, story_id=story_id, base_branch=root_plan.branch, detail=error.detail,
            )
            raise LaneEscalated(_warned(outcome, self._comments.post(comment, repo_dir))) from error
        recorder.base_built(root_plan)

    def _run_subtask(
        self,
        recorder: StoryRecorderService,
        story_id: str,
        subtask: SubtaskPlan,
        first: bool,
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        task_digest: str,
        stop: StopSignal,
        watch: PlanWatchService | None,
    ) -> tuple[Comment, ...]:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(subtask.id, None))
        if watch is not None and not watch.pick(subtask.id):
            raise LaneStopped(recorder.yielded(subtask.id))
        card = self._board.show(subtask.id, repo_dir=repo_dir)
        parent = self._board.show(story_id, repo_dir=repo_dir)
        self._refuse_uncut(recorder, story_id, subtask, plan, repo_dir)
        row = recorder.started(subtask_id=subtask.id, first=first)
        chosen = plan.checkpoints.get(subtask.id) if plan.resuming else self._open_checkpoint(subtask.id, task_digest)
        checkpoint = self._unless_stale(chosen, card, story_id)
        result = self._driver.drive(
            card=card, parent=parent, subtask=row, repo_dir=repo_dir, commands=commands,
            allow_no_verification=allow_no_verification, stop=stop, resume_from=checkpoint,
        )
        recorder.add_warnings(result.warnings)
        if result.status == "stopped":
            raise LaneStopped(recorder.stopped(subtask.id, result.before_phase, subtask_row="started"))
        if result.status == "escalated":
            outcome = recorder.escalated(subtask.id, result.failed_phase, result.detail, subtask_row="started")
            phase = result.failed_phase or ""
            comment = compose_escalated(
                run_id=self._comments.run_id, card_id=subtask.id, token=self._comments.token, failed_phase=phase,
                detail=result.detail, reason=agent_reason(result.results, phase),
            )
            raise LaneEscalated(_warned(outcome, self._comments.post(comment, repo_dir)))
        recorder.subtask_done(subtask.id, row.branch)
        review = self._read_again(recorder, story_id, card, row.branch, repo_dir)
        done = compose_done(
            run_id=self._comments.run_id, card_id=subtask.id, results=result.results, branch=row.branch,
            resumed_at=result.resumed_at,
        )
        return (done, *review)

    def _refuse_uncut(
        self, recorder: StoryRecorderService, story_id: str, subtask: SubtaskPlan, plan: SupervisorPlan, repo_dir: Path,
    ) -> None:
        row = plan.rows[story_id][1][subtask.id]
        detail = None if self._lost is None else self._lost.cannot_cut(repo_dir, row.branch, row.base_branch)
        if detail is None:
            return
        outcome = recorder.escalated(subtask.id, "worktree", detail)
        comment = compose_escalated(
            run_id=self._comments.run_id, card_id=subtask.id, token=self._comments.token, failed_phase="worktree",
            detail=detail, reason=None,
        )
        raise LaneEscalated(_warned(outcome, self._comments.post(comment, repo_dir)))

    def _read_again(
        self, recorder: StoryRecorderService, story_id: str, before: Card, branch: str, repo_dir: Path,
    ) -> tuple[Comment, ...]:
        try:
            now = self._board.show(before.id, repo_dir=repo_dir)
            story = self._board.show(story_id, repo_dir=repo_dir)
        except BoardError as error:
            recorder.add_warnings([f"could not read {before.id} again after its walk: {error}"])
            return ()
        run_id = self._comments.run_id
        comments: list[Comment] = []
        fields = changed_fields(before, now)
        if fields:
            named = " and ".join(fields)
            self._warn(
                story_id, before.id, "card_edited_while_running",
                f"card {before.id} was edited while it was built: its {named} changed; it needs review",
                fields=list(fields),
            )
            comments.append(
                compose_edited_while_running(
                    run_id=run_id, card_id=before.id, fields=fields, title=now.title, description=now.description,
                ),
            )
        if is_out_of_play(now.status):
            self._warn(
                story_id, before.id, "card_canceled_while_running",
                f"card {before.id} went {now.status} while it was built: it was finished and its work is kept on branch"
                f" {branch}",
                status=now.status, branch=branch,
            )
            comments.append(
                compose_canceled_while_running(run_id=run_id, card_id=before.id, status=now.status, branch=branch),
            )
        if is_out_of_play(story.status):
            comments.append(
                compose_story_canceled_while_running(
                    run_id=run_id, card_id=before.id, story_id=story_id, branch=branch,
                ),
            )
        return tuple(comments)

    def _warn(self, story_id: str, card_id: str, code: str, text: str, **extra: object) -> None:
        self._records.record_notice(
            "warning", {"code": code, "text": text, **extra}, story_id=story_id, card_id=card_id,
        )

    def _open_checkpoint(self, card_id: str, task_digest: str) -> RunCheckpoint | None:
        found = self._records.latest_open_checkpoint(card_id, CARD_WORKFLOW)
        if found is not None and is_continuable(found.digest, found.agent, task_digest):
            return found
        return None

    def _unless_stale(self, checkpoint: RunCheckpoint | None, card: Card, story_id: str) -> RunCheckpoint | None:
        if not isinstance(checkpoint, RunCheckpoint):
            return checkpoint
        fields = stale_fields(checkpoint.agent, card.title, card.description)
        if not fields:
            return checkpoint
        text = (
            f"dropped checkpoint {checkpoint.seq} of card {card.id}: it was saved for another {' and '.join(fields)};"
            " the walk starts afresh"
        )
        self._records.record_notice(
            "warning", {"code": "stale_checkpoint_dropped", "text": text, "fields": list(fields)},
            story_id=story_id, card_id=card.id,
        )
        return None


def _warned(outcome: LaneOutcome, warnings: Sequence[str]) -> LaneOutcome:
    return replace(outcome, warnings=(*outcome.warnings, *warnings))
