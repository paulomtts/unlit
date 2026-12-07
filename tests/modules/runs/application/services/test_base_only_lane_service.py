from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.builders import a_story_plan
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.comments import compose_base_failed
from unlit.modules.runs.application.logic.merged_base import no_tips_message
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.errors import BaseFailed, BoardLockError, SubtaskWalkError, WorkflowStepError
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

REPO = Path("/w/repo")
J, OTHER_STORY = "j", "k"
BRANCH = "m7/base-j"
ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("a", "b"))
WT = Path("/w/repo/.claude/worktrees/m7/base-j")
A, B = "m7/a", "m7/b"
J_TIP = "m7/j-tip"
STORY = a_story_plan(J, ["a", "b"], "todo", [])
SUITE = ("uv run pytest",)
CHECKPOINT = "checkpoint 7 of base-j"
OTHER_CHECKPOINT = "checkpoint 3 of base-other"
RESUMED = "the tip it was resolving"
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
CONFLICT = TipMerge(conflict=True, files=("src/app.py", "README.md"), already_merged=False)
DONE = WalkEnd("done")
PARKED = WalkEnd("stopped", None, "stopped before verify")
NO_RESOLVER = (
    f"conflict merging m7/b into the merged base m7/base-j (src/app.py, README.md): no resolver is available, so the merge"
    f" is left in progress in {WT} for a human"
)
BASES = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
SUBTASK = SubtaskRun(card_id="base-j", branch=BRANCH, base_branch=A, status="started", worktree_path=WT)
STORY_RECORDED = ("record_story", BASES)
SUBTASK_RECORDED = ("record_subtask", "bases", SUBTASK)
HEAD = ("resolve_ref", WT, "MERGE_HEAD")
CUT = [("ref_exists", REPO, A), ("ref_exists", REPO, B), ("ensure_worktree", BRANCH, A, WT, REPO)]
MERGE_B = ("merge_tip", REPO, WT, BRANCH, A, B)
VERIFY = ("verify_suite", WT, SUITE, False)
STOPPED = LaneOutcome(kind="stopped", story=J, level=None)
OTHERS_OUTCOME = LaneOutcome(kind="done", story=OTHER_STORY, level=0)
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
RUN_ID = "20260930T080030Z-0000000a"
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
BASE_FAILED_KEY = f"{RUN_ID}/{J}/base-failed"


def a_plan(checkpoints: Mapping[str, object] | None = None) -> SupervisorPlan:
    return SupervisorPlan(
        stories=(STORY,), levels=(), roots={J: ROOT}, tips={J: J_TIP, "a": A, "b": B}, rows={},
        checkpoints=dict(checkpoints or {}),
    )


@dataclass
class BaseOnlyRig:
    lane: BaseOnlyLaneService
    journal: list[tuple]
    board: FakeRunsBoard
    outbox: FakeOutboxRecords

    def posts(self) -> list[tuple]:
        return [write for write in self.board.board.writes if write[0] == "comment_add"]


def a_base_only_rig(
    *,
    refs: Mapping[str, bool] | None = None,
    resolved: Mapping[str, str | None] | None = None,
    ensured: BaseException | None = None,
    merges: Mapping[str, TipMerge] | None = None,
    verdict: SuiteVerdict = SuiteVerdict("verified"),
    ends: Sequence[WalkEnd | Exception] = (),
    walker: bool = True,
) -> BaseOnlyRig:
    journal: list[tuple] = []
    steps = FakeWorkflowSteps(
        refs={A: True, B: True} if refs is None else refs, resolved=resolved, ensured=ensured,
        merges={B: CLEAN} if merges is None else merges, verdict=verdict, journal=journal,
    )
    records = FakeRunRecords(journal, caller_holds=True)
    walking = FakeSubtaskWalker(ends, journal) if walker else None
    board = FakeRunsBoard()
    board.board.add_card("story j", card_id=J)
    outbox = FakeOutboxRecords(records=records)
    poster = RunCommentService(CommentOutboxService(outbox, board, FakeClock(NOW)), FakeClock(NOW), RUN_ID, "lease-token")
    lane = BaseOnlyLaneService(BasesService(steps, walking, records), records, poster)
    return BaseOnlyRig(lane, journal, board, outbox)


def a_lane(**given) -> tuple[BaseOnlyLaneService, list[tuple]]:
    rig = a_base_only_rig(**given)
    return rig.lane, rig.journal


def run(
    lane: BaseOnlyLaneService,
    stop: StopSignal,
    finished: dict[str, LaneOutcome],
    *,
    tips: Sequence[str] = (A, B),
    plan: SupervisorPlan | None = None,
) -> str:
    return lane.run(
        STORY, ROOT, tips, plan=a_plan() if plan is None else plan, repo_dir=REPO, commands=list(SUITE),
        allow_no_verification=False, stop=stop, finished=finished,
    )


def walk(tip: str, files: Sequence[str], stop: StopSignal, resume_from: object | None = None) -> tuple:
    context = {
        "merge_tip": tip, "conflict_files": list(files), "suite_cmds": list(SUITE), "allow_no_verification": False,
        "caller_provided": False, "provided_verification": None,
    }
    return ("walk_integrate", "bases", SUBTASK, REPO, SUITE, context, stop, resume_from)


def test_a_built_base_answers_the_storys_tip_and_finishes_done_with_its_base():
    lane, journal = a_lane()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    tip = run(lane, stop, finished)

    assert tip == J_TIP
    assert tip != ROOT.branch
    assert journal == [*CUT, MERGE_B, VERIFY]
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, J: LaneOutcome(kind="done", story=J, level=None, base=ROOT)}
    assert finished[OTHER_STORY] is OTHERS_OUTCOME
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_lane_that_finds_the_stop_fired_builds_nothing():
    lane, journal = a_lane()
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, stop, finished)

    assert caught.value.outcome == STOPPED
    assert (caught.value.outcome.before_phase, caught.value.outcome.base) == (None, None)
    assert journal == []
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("lane_given, detail, expected_journal", [
    pytest.param({"refs": {A: True, B: False}},
                 "cannot build the merged base m7/base-j: blocker tip m7/b does not exist in /w/repo",
                 [("ref_exists", REPO, A), ("ref_exists", REPO, B)], id="a missing tip"),
    pytest.param({"verdict": SuiteVerdict("failed", RED)},
                 f"the merged base m7/base-j failed its verification in {WT}: {RED}", [*CUT, MERGE_B, VERIFY],
                 id="a red suite"),
    pytest.param({"merges": {B: CONFLICT}, "walker": False}, NO_RESOLVER, [*CUT, MERGE_B],
                 id="a conflict with no resolver"),
])
def test_a_failed_base_escalates_at_base_and_triggers_the_stop(lane_given, detail, expected_journal):
    lane, journal = a_lane(**lane_given)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="escalated", story=J, level=None, failed_phase="base", detail=detail)
    assert (caught.value.outcome.subtask, caught.value.outcome.warnings) == (None, ())
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert (cause.detail, cause.stopped) == (detail, False)
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}
    assert journal == expected_journal


def test_a_parked_resolver_stops_the_lane_without_triggering_the_stop():
    lane, journal = a_lane(merges={B: CONFLICT}, ends=[PARKED])
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, stop, finished)

    assert caught.value.outcome == STOPPED
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert cause.stopped is True
    assert (stop.triggered, stop.primary) == (False, None)
    assert journal == [*CUT, MERGE_B, STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files, stop)]
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("lane_given, tips, error, detail", [
    pytest.param({"ensured": WorkflowStepError("git fell over")}, (A, B), WorkflowStepError,
                 "WorkflowStepError: git fell over", id="a workflow step failure"),
    pytest.param({}, (), ValueError, "ValueError: " + no_tips_message(BRANCH), id="no tips"),
    pytest.param({"merges": {B: CONFLICT}, "ends": [SubtaskWalkError("the workflow refused the walk")]}, (A, B),
                 SubtaskWalkError, "SubtaskWalkError: the workflow refused the walk", id="a walk the workflow refused"),
])
def test_any_other_error_escalates_with_its_type_and_message_and_no_phase(lane_given, tips, error, detail):
    lane, _ = a_lane(**lane_given)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, stop, finished, tips=tips)

    assert caught.value.outcome == LaneOutcome(kind="escalated", story=J, level=None, detail=detail)
    assert caught.value.outcome.failed_phase is None
    assert type(caught.value.__cause__) is error
    assert detail == f"{error.__name__}: {caught.value.__cause__}"
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_keyboard_interrupt_is_not_swallowed():
    interrupt = KeyboardInterrupt()
    lane, journal = a_lane(ensured=interrupt)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(KeyboardInterrupt) as caught:
        run(lane, stop, finished)

    assert caught.value is interrupt
    assert journal == CUT
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("checkpoints, resumed", [
    pytest.param({"base-j": CHECKPOINT, "base-other": OTHER_CHECKPOINT}, True, id="the storys checkpoint"),
    pytest.param({"base-other": OTHER_CHECKPOINT}, False, id="only another cards checkpoint"),
])
def test_the_plans_resolver_checkpoint_of_the_story_resumes_its_base(checkpoints, resumed):
    lane, journal = a_lane(resolved={"MERGE_HEAD": None}, ends=[DONE])
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    tip = run(lane, stop, finished, plan=a_plan(checkpoints))

    resume = [HEAD, STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), stop, CHECKPOINT)] if resumed else []
    assert journal == [*CUT, *resume, MERGE_B, VERIFY]
    assert all(entry[-1] != OTHER_CHECKPOINT for entry in journal if entry[0] == "walk_integrate")
    assert (tip, finished) == (J_TIP, {J: LaneOutcome(kind="done", story=J, level=None, base=ROOT)})


def test_a_conflicting_tip_is_resolved_through_the_walker_the_bases_were_built_with():
    lane, journal = a_lane(merges={B: CONFLICT}, ends=[DONE])
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    tip = run(lane, stop, finished)

    assert journal == [*CUT, MERGE_B, STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files, stop), VERIFY]
    assert (tip, finished) == (J_TIP, {J: LaneOutcome(kind="done", story=J, level=None, base=ROOT)})
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_failed_base_posts_a_base_failed_comment_on_the_story():
    rig = a_base_only_rig(verdict=SuiteVerdict("failed", RED))

    with pytest.raises(LaneEscalated) as caught:
        run(rig.lane, StopSignal(), {})

    detail = f"the merged base m7/base-j failed its verification in {WT}: {RED}"
    comment = compose_base_failed(run_id=RUN_ID, story_id=J, base_branch=BRANCH, detail=detail)
    assert (rig.posts(), caught.value.outcome.warnings) == ([("comment_add", J, comment.body, "unlit")], ())


def test_a_refused_base_failed_comment_is_a_warning_on_the_outcome():
    rig = a_base_only_rig(verdict=SuiteVerdict("failed", RED))
    rig.board.lock_error = LOCK_BUSY

    with pytest.raises(LaneEscalated) as caught:
        run(rig.lane, StopSignal(), {})

    assert (caught.value.outcome.warnings, rig.posts()) == (
        (f"board comment {BASE_FAILED_KEY} on card {J} not posted (attempt 1 of 3), will retry: the board lock is busy",),
        [],
    )


def test_a_stopped_resolver_posts_no_comment():
    rig = a_base_only_rig(merges={B: CONFLICT}, ends=[PARKED])

    with pytest.raises(LaneStopped):
        run(rig.lane, StopSignal(), {})

    assert (rig.posts(), rig.outbox.rows) == ([], {})


def test_a_base_failed_comment_whose_flush_fails_escalates_with_no_phase():
    rig = a_base_only_rig(verdict=SuiteVerdict("failed", RED))
    rig.outbox.errors["pending_comments"] = [RuntimeError("the outbox is gone")]
    stop = StopSignal()

    with pytest.raises(LaneEscalated) as caught:
        run(rig.lane, stop, {})

    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=J, level=None, detail="RuntimeError: the outbox is gone",
    )
    assert (type(caught.value.__cause__), stop.primary, [row.state for row in rig.outbox.rows.values()]) == (
        RuntimeError, J, ["pending"],
    )
