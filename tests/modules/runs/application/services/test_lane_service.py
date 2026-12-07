from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.builders import a_checkpoint, a_story_plan, a_subtask_plan
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.errors import BaseFailed, BoardError, WorkflowStepError
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan

REPO = Path("/w/repo")
SUITE = ("uv run pytest",)
TASK_DIGEST = "task-digest-1"
S, J, J0, DONE_STORY, CLOSED_MERGED, OTHER_STORY = "S", "J", "J0", "D", "C", "K"
A, B = "m7/a", "m7/b"
BRANCH, BRANCH0 = "m7/base-j", "m7/base-j0"
WT = Path("/w/repo/.claude/worktrees/m7/base-j")
WT0 = Path("/w/repo/.claude/worktrees/m7/base-j0")
TIP_ROOT = RootPlan(kind="tip", branch=A, blockers=("a",))
ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("b", "a"))
ROOT0 = RootPlan(kind="merged", branch=BRANCH0, blockers=("a", "b"))
CLOSED_ROOT = RootPlan(kind="merged", branch="m7/base-c", blockers=("a", "b"))
STORY_S = a_story_plan(S, ["a"], "todo", [a_subtask_plan("s1"), a_subtask_plan("s2")])
STORY_J = a_story_plan(J, ["b", "a"], "todo", [a_subtask_plan("j1")])
STORY_J0 = a_story_plan(J0, ["a", "b"], "todo", [])
STORY_D = a_story_plan(DONE_STORY, ["a"], "done", [a_subtask_plan("d1", "done")])
STORY_C = a_story_plan(CLOSED_MERGED, ["a", "b"], "done", [])
S_TIP, J_TIP, J0_TIP, D_TIP, C_TIP = "m7/s2", "m7/j1", "m7/j0-tip", "m7/d1", "m7/c-tip"
S_ROW = StoryRun(card_id=S, title="story S", level=0, status="pending")
S1_ROW = SubtaskRun(card_id="s1", branch="m7/s1", base_branch=A, status="pending")
S2_ROW = SubtaskRun(card_id="s2", branch="m7/s2", base_branch="m7/s1", status="pending")
J_ROW = StoryRun(card_id=J, title="story J", level=1, status="pending")
J1_ROW = SubtaskRun(card_id="j1", branch="m7/j1", base_branch=BRANCH, status="pending")
PLANNED_S = PlannedStory(story=STORY_S, level=0, bases={"s1": A, "s2": "m7/s1"}, tip=S_TIP)
PLANNED_J = PlannedStory(story=STORY_J, level=1, bases={"j1": BRANCH}, tip=J_TIP)
CARDS = {S: ("s1", "s2"), J: ("j1",)}
OTHERS_OUTCOME = LaneOutcome(kind="done", story=OTHER_STORY, level=0)
TURN = a_checkpoint("s1", 4, "turn", phase="review", digest=TASK_DIGEST)
PLAN_CHECKPOINT = "checkpoint 9 of s1"
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
CONFLICT = TipMerge(conflict=True, files=("src/app.py",), already_merged=False)
DONE = WalkEnd("done")
PARKED = WalkEnd("stopped", None, "stopped before verify")
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
RESOLVER_CHECKPOINT = "checkpoint 7 of base-J"
OTHER_RESOLVER_CHECKPOINT = "checkpoint 3 of base-K"
RESUMED = "the tip it was resolving"
BASES = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
RESOLVER = SubtaskRun(card_id="base-J", branch=BRANCH, base_branch=B, status="started", worktree_path=WT)
CUT = [("ref_exists", REPO, B), ("ref_exists", REPO, A), ("ensure_worktree", BRANCH, B, WT, REPO)]
MERGE_A = ("merge_tip", REPO, WT, BRANCH, B, A)
VERIFY = ("verify_suite", WT, SUITE, False)
HEAD = ("resolve_ref", WT, "MERGE_HEAD")
CUT0 = [("ref_exists", REPO, A), ("ref_exists", REPO, B), ("ensure_worktree", BRANCH0, A, WT0, REPO)]
MERGE0 = ("merge_tip", REPO, WT0, BRANCH0, A, B)
VERIFY0 = ("verify_suite", WT0, SUITE, False)


def a_plan(*pending: PlannedStory, checkpoints: Mapping[str, object] | None = None, resuming: bool = False) -> SupervisorPlan:
    return SupervisorPlan(
        stories=(STORY_S, STORY_J, STORY_J0, STORY_D, STORY_C),
        levels=tuple((each,) for each in pending),
        roots={S: TIP_ROOT, J: ROOT, J0: ROOT0, DONE_STORY: TIP_ROOT, CLOSED_MERGED: CLOSED_ROOT},
        tips={"a": A, "b": B, S: S_TIP, J: J_TIP, J0: J0_TIP, DONE_STORY: D_TIP, CLOSED_MERGED: C_TIP},
        rows={S: (S_ROW, {"s1": S1_ROW, "s2": S2_ROW}), J: (J_ROW, {"j1": J1_ROW})},
        checkpoints=dict(checkpoints or {}),
        resuming=resuming,
    )


def a_lane(
    *,
    drives: Mapping[str, SubtaskDrive | BaseException] | None = None,
    triggers: Mapping[str, str] | None = None,
    open_checkpoints: Mapping[tuple[str, str], RunCheckpoint | Exception] | None = None,
    failing: Sequence[str] = (),
    refs: Mapping[str, bool] | None = None,
    resolved: Mapping[str, str | None] | None = None,
    ensured: BaseException | None = None,
    merges: Mapping[str, TipMerge] | None = None,
    verdict: SuiteVerdict = SuiteVerdict("verified"),
    ends: Sequence[WalkEnd | Exception] = (),
) -> tuple[LaneService, list[tuple]]:
    journal: list[tuple] = []
    records = FakeRunRecords(journal, open_checkpoints=open_checkpoints)
    board = FakeRunsBoard(journal=journal)
    for story_id, subtask_ids in CARDS.items():
        board.board.add_card(f"story {story_id}", card_id=story_id)
        for subtask_id in subtask_ids:
            board.board.add_card(f"subtask {subtask_id}", card_id=subtask_id, parent_id=story_id)
    board.failing = set(failing)
    steps = FakeWorkflowSteps(
        refs={A: True, B: True} if refs is None else refs, resolved=resolved, ensured=ensured,
        merges={A: CLEAN, B: CLEAN} if merges is None else merges, verdict=verdict, journal=journal,
    )
    bases = BasesService(steps, FakeSubtaskWalker(ends, journal), records)
    driver = FakeSubtaskDriver(drives, journal, triggers)
    return LaneService(records, board, bases, BaseOnlyLaneService(bases, records), driver, StoryRecorderService), journal


def run(lane: LaneService, story, plan: SupervisorPlan, stop: StopSignal, finished: dict[str, LaneOutcome]) -> str:
    return lane.run(
        story, plan=plan, repo_dir=REPO, commands=list(SUITE), allow_no_verification=False, task_digest=TASK_DIGEST,
        stop=stop, finished=finished,
    )


def story_written(row: StoryRun, status: str) -> tuple:
    return ("record_story", row.model_copy(update={"status": status}))


def subtask_written(story_id: str, row: SubtaskRun, status: str) -> tuple:
    return ("record_subtask", story_id, row.model_copy(update={"status": status}))


def started(story_row: StoryRun, row: SubtaskRun, stop: StopSignal, *, first: bool, resume_from: object = None) -> list[tuple]:
    story_id = story_row.card_id
    story = [story_written(story_row, "started")] if first else []
    drive = ("drive", row.card_id, story_id, row.model_copy(update={"status": "started"}), REPO, SUITE, False, stop, resume_from)
    return [("show", row.card_id, REPO), ("show", story_id, REPO), subtask_written(story_id, row, "started"), *story, drive]


def clean(story_row: StoryRun, row: SubtaskRun, stop: StopSignal, *, first: bool, resume_from: object = None) -> list[tuple]:
    return [*started(story_row, row, stop, first=first, resume_from=resume_from), subtask_written(story_row.card_id, row, "done")]


def walk(tip: str, files: Sequence[str], stop: StopSignal, resume_from: object | None = None) -> tuple:
    context = {
        "merge_tip": tip, "conflict_files": list(files), "suite_cmds": list(SUITE), "allow_no_verification": False,
        "caller_provided": False, "provided_verification": None,
    }
    return ("walk_integrate", "bases", RESOLVER, REPO, SUITE, context, stop, resume_from)


def test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip():
    lane, journal = a_lane()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    tip = run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert tip == S_TIP
    assert journal == [
        *clean(S_ROW, S1_ROW, stop, first=True), *clean(S_ROW, S2_ROW, stop, first=False), story_written(S_ROW, "done"),
    ]
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, S: LaneOutcome(kind="done", story=S, level=0, completed=("s1", "s2"))}
    assert finished[OTHER_STORY] is OTHERS_OUTCOME
    assert (stop.triggered, stop.primary) == (False, None)


def test_the_warnings_of_every_drive_ride_on_the_outcome_in_order():
    first = SubtaskDrive("done", warnings=("w1",))
    lane, _ = a_lane(drives={"s1": first, "s2": SubtaskDrive("done", warnings=("w2", "w3"))})
    escalating, _ = a_lane(drives={"s1": first, "s2": SubtaskDrive("escalated", "review", "gave up", warnings=("w2",))})
    finished: dict[str, LaneOutcome] = {}

    run(lane, STORY_S, a_plan(PLANNED_S), StopSignal(), finished)
    with pytest.raises(LaneEscalated) as caught:
        run(escalating, STORY_S, a_plan(PLANNED_S), StopSignal(), {})

    assert finished[S].warnings == ("w1", "w2", "w3")
    assert (caught.value.outcome.warnings, caught.value.outcome.completed) == (("w1", "w2"), ("s1",))


def test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase():
    lane, journal = a_lane(drives={"s1": SubtaskDrive("escalated", failed_phase="review", detail="gave up after 3 attempts")})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=S, level=0, subtask="s1", failed_phase="review", detail="gave up after 3 attempts",
    )
    assert journal == [
        *started(S_ROW, S1_ROW, stop, first=True), subtask_written(S, S1_ROW, "escalated"), story_written(S_ROW, "escalated"),
    ]
    assert (stop.triggered, stop.primary) == (True, S)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_stopped_drive_parks_the_lane_without_triggering_the_stop():
    lane, journal = a_lane(drives={"s1": SubtaskDrive("stopped", before_phase="verify")})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=S, level=0, subtask="s1", before_phase="verify")
    assert journal == [
        *started(S_ROW, S1_ROW, stop, first=True), subtask_written(S, S1_ROW, "stopped"), story_written(S_ROW, "stopped"),
    ]
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next():
    lane, journal = a_lane(triggers={"s1": OTHER_STORY})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=S, level=0, subtask="s2", completed=("s1",))
    assert caught.value.outcome.before_phase is None
    assert journal == [*clean(S_ROW, S1_ROW, stop, first=True), story_written(S_ROW, "stopped")]
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_lane_that_finds_the_stop_fired_drives_nothing():
    lane, journal = a_lane()
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=S, level=0, subtask="s1")
    assert journal == [story_written(S_ROW, "stopped")]
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("lane_given, error, detail, before, row, completed", [
    pytest.param({"drives": {"s1": RuntimeError("harness vanished")}}, RuntimeError, "RuntimeError: harness vanished",
                 lambda stop: started(S_ROW, S1_ROW, stop, first=True), S1_ROW, (), id="the driver raises"),
    pytest.param({"failing": ["s1"]}, BoardError, "BoardError: card s1 is failing",
                 lambda stop: [("show", "s1", REPO)], S1_ROW, (), id="the subtasks board read fails"),
    pytest.param({"failing": [S]}, BoardError, "BoardError: card S is failing",
                 lambda stop: [("show", "s1", REPO), ("show", S, REPO)], S1_ROW, (), id="the storys board read fails"),
    pytest.param({"open_checkpoints": {("s1", "task"): RuntimeError("checkpoints table unreadable")}}, RuntimeError,
                 "RuntimeError: checkpoints table unreadable", lambda stop: started(S_ROW, S1_ROW, stop, first=True)[:-1],
                 S1_ROW, (), id="the checkpoint read fails"),
    pytest.param({"drives": {"s2": RuntimeError("harness vanished")}}, RuntimeError, "RuntimeError: harness vanished",
                 lambda stop: [*clean(S_ROW, S1_ROW, stop, first=True), *started(S_ROW, S2_ROW, stop, first=False)],
                 S2_ROW, ("s1",), id="the second subtasks driver raises"),
])
def test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message(
    lane_given, error, detail, before, row, completed,
):
    lane, journal = a_lane(**lane_given)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=S, level=0, subtask=row.card_id, detail=detail, completed=completed,
    )
    assert caught.value.outcome.failed_phase is None
    assert type(caught.value.__cause__) is error
    assert detail == f"{error.__name__}: {caught.value.__cause__}"
    assert journal == [*before(stop), subtask_written(S, row, "escalated"), story_written(S_ROW, "escalated")]
    assert (stop.triggered, stop.primary) == (True, S)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_keyboard_interrupt_from_the_driver_is_not_swallowed():
    interrupt = KeyboardInterrupt()
    lane, journal = a_lane(drives={"s1": interrupt})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(KeyboardInterrupt) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value is interrupt
    assert journal == started(S_ROW, S1_ROW, stop, first=True)
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("open_checkpoints, resumed", [
    pytest.param({("s1", "task"): TURN}, TURN, id="a turn under the task digest"),
    pytest.param({("s1", "task"): a_checkpoint("s1", 4, "turn", phase="review", digest="task-digest-0")}, None,
                 id="another digest"),
    pytest.param({("s1", "task"): a_checkpoint("s1", 4, "parked", digest=TASK_DIGEST)}, None, id="no turn left"),
    pytest.param({("s1", "integrate"): a_checkpoint("s1", 4, "turn", phase="resolve", workflow="integrate", digest=TASK_DIGEST)},
                 None, id="only an integrate checkpoint"),
    pytest.param({}, None, id="none"),
])
def test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh(open_checkpoints, resumed):
    lane, journal = a_lane(open_checkpoints=open_checkpoints)
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    tip = run(lane, STORY_S, a_plan(PLANNED_S, checkpoints={"s1": PLAN_CHECKPOINT}), stop, finished)

    assert journal == [
        *clean(S_ROW, S1_ROW, stop, first=True, resume_from=resumed), *clean(S_ROW, S2_ROW, stop, first=False),
        story_written(S_ROW, "done"),
    ]
    assert [entry[-1] for entry in journal if entry[0] == "drive"] == [resumed, None]
    assert (tip, finished) == (S_TIP, {S: LaneOutcome(kind="done", story=S, level=0, completed=("s1", "s2"))})


def test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one():
    unread = RuntimeError("the open checkpoints are never read on a resume")
    lane, journal = a_lane(open_checkpoints={("s1", "task"): unread, ("s2", "task"): unread})
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    tip = run(lane, STORY_S, a_plan(PLANNED_S, checkpoints={"s1": PLAN_CHECKPOINT}, resuming=True), stop, finished)

    assert journal == [
        *clean(S_ROW, S1_ROW, stop, first=True, resume_from=PLAN_CHECKPOINT), *clean(S_ROW, S2_ROW, stop, first=False),
        story_written(S_ROW, "done"),
    ]
    assert (tip, finished) == (S_TIP, {S: LaneOutcome(kind="done", story=S, level=0, completed=("s1", "s2"))})
    assert (stop.triggered, stop.primary) == (False, None)


@pytest.mark.parametrize("story, broken", [
    pytest.param(STORY_S, lambda plan: plan.roots.pop(S), id="a story missing from the roots"),
    pytest.param(STORY_J, lambda plan: plan.tips.pop("a"), id="a blocker missing from the tips"),
    pytest.param(STORY_S, lambda plan: plan.rows.pop(S), id="a story missing from the rows"),
])
def test_a_plan_missing_the_storys_entry_raises_key_error_before_anything_is_written(story, broken):
    lane, journal = a_lane()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    plan = a_plan(PLANNED_S, PLANNED_J)
    broken(plan)

    with pytest.raises(KeyError):
        run(lane, story, plan, stop, finished)

    assert journal == []
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("story, tip", [
    pytest.param(STORY_D, D_TIP, id="a done story on a tip root"),
    pytest.param(STORY_C, C_TIP, id="a closed subtask-less story on a merged root"),
])
def test_a_story_with_nothing_left_answers_its_tip_and_does_nothing(story, tip):
    lane, journal = a_lane()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    answer = run(lane, story, a_plan(PLANNED_S), stop, finished)

    assert (answer, journal) == (tip, [])
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("checkpoints, resumed", [
    pytest.param({}, False, id="no resolver checkpoint"),
    pytest.param({"base-J": RESOLVER_CHECKPOINT, "base-K": OTHER_RESOLVER_CHECKPOINT}, True, id="the storys resolver checkpoint"),
    pytest.param({"base-K": OTHER_RESOLVER_CHECKPOINT}, False, id="only another cards resolver checkpoint"),
])
def test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask(checkpoints, resumed):
    lane, journal = a_lane(resolved={"MERGE_HEAD": None}, ends=[DONE])
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    tip = run(lane, STORY_J, a_plan(PLANNED_J, checkpoints=checkpoints), stop, finished)

    resume = [HEAD, ("record_story", BASES), ("record_subtask", "bases", RESOLVER), walk(RESUMED, (), stop, RESOLVER_CHECKPOINT)]
    assert journal == [
        *CUT, *(resume if resumed else []), MERGE_A, VERIFY, *clean(J_ROW, J1_ROW, stop, first=True),
        story_written(J_ROW, "done"),
    ]
    assert all(entry[-1] != OTHER_RESOLVER_CHECKPOINT for entry in journal if entry[0] == "walk_integrate")
    assert tip == J_TIP
    assert finished == {
        OTHER_STORY: OTHERS_OUTCOME, J: LaneOutcome(kind="done", story=J, level=1, completed=("j1",), base=ROOT),
    }
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base():
    lane, journal = a_lane()
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=J, level=1, subtask="j1")
    assert caught.value.outcome.base is None
    assert journal == [story_written(J_ROW, "stopped")]
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("lane_given, detail, before", [
    pytest.param({"refs": {A: False, B: True}},
                 "cannot build the merged base m7/base-j: blocker tip m7/a does not exist in /w/repo",
                 [("ref_exists", REPO, B), ("ref_exists", REPO, A)], id="a missing tip"),
    pytest.param({"verdict": SuiteVerdict("failed", RED)}, f"the merged base m7/base-j failed its verification in {WT}: {RED}",
                 [*CUT, MERGE_A, VERIFY], id="a red suite"),
])
def test_a_failed_base_escalates_the_story_at_base(lane_given, detail, before):
    lane, journal = a_lane(**lane_given)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="escalated", story=J, level=1, failed_phase="base", detail=detail)
    assert (caught.value.outcome.subtask, caught.value.outcome.base) == (None, None)
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert (cause.detail, cause.stopped) == (detail, False)
    assert journal == [*before, story_written(J_ROW, "escalated")]
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated():
    lane, journal = a_lane(merges={A: CONFLICT}, ends=[PARKED])
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=J, level=1)
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert cause.stopped is True
    assert journal == [
        *CUT, MERGE_A, ("record_story", BASES), ("record_subtask", "bases", RESOLVER), walk(A, CONFLICT.files, stop),
        story_written(J_ROW, "stopped"),
    ]
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask():
    lane, journal = a_lane(ensured=WorkflowStepError("git fell over"))
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="escalated", story=J, level=1, detail="WorkflowStepError: git fell over")
    assert (caught.value.outcome.subtask, caught.value.outcome.failed_phase) == (None, None)
    assert type(caught.value.__cause__) is WorkflowStepError
    assert journal == [*CUT, story_written(J_ROW, "escalated")]
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_an_escalation_after_the_base_keeps_the_base_on_its_outcome():
    lane, journal = a_lane(drives={"j1": SubtaskDrive("escalated", "verify", "red suite")})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=J, level=1, subtask="j1", failed_phase="verify", detail="red suite", base=ROOT,
    )
    assert journal == [
        *CUT, MERGE_A, VERIFY, *started(J_ROW, J1_ROW, stop, first=True), subtask_written(J, J1_ROW, "escalated"),
        story_written(J_ROW, "escalated"),
    ]
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_an_open_subtask_less_merged_story_runs_the_base_only_lane():
    lane, journal = a_lane()
    failing, _ = a_lane(verdict=SuiteVerdict("failed", RED))
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    tip = run(lane, STORY_J0, a_plan(PLANNED_S), stop, finished)
    with pytest.raises(LaneEscalated) as caught:
        run(failing, STORY_J0, a_plan(PLANNED_S), StopSignal(), {})

    assert tip == J0_TIP
    assert journal == [*CUT0, MERGE0, VERIFY0]
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, J0: LaneOutcome(kind="done", story=J0, level=None, base=ROOT0)}
    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=J0, level=None, failed_phase="base",
        detail=f"the merged base {BRANCH0} failed its verification in {WT0}: {RED}",
    )
    assert (stop.triggered, stop.primary) == (False, None)
