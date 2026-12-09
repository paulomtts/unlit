import asyncio
import threading
from collections.abc import Callable, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from typing import Any, Literal

import pytest

from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    CLEAN_MERGE,
    DIGESTS,
    EDITS,
    INTEGRATION,
    INTEGRATION_WORKTREE,
    MILESTONE_RUN_ID,
    NO_LONGER_RESOLVES,
    NOW,
    PROBLEMS,
    ROOT,
    RUN_ID,
    TASK_DIGEST,
    TOKEN,
    A,
    AskedDigests,
    B,
    Rig,
    a_bare_rig,
    a_milestone_rig,
    a_recorded_milestone_run,
    a_rig,
    checked_task_digest,
    digests_by_run,
    edited_task_digest,
    post,
    refusing_edits,
    repair_digest,
    run_end,
)
from tests.modules.runs.builders import a_checkpoint, a_plan_id, an_attempt
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import (
    compose_canceled,
    compose_done,
    compose_escalated,
    compose_run_end,
)
from unlit.modules.runs.application.logic.milestone_integration import (
    final_verification_failure,
    integrate_resolver_detail,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import (
    BoardLockError,
    CardStatusError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import CheckConfig, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd

OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=12.9)
EARLIER = NOW - timedelta(hours=1)
LIVE_LEASE = LeaseHolder(run_id=RUN_ID, pid=4242, host="box", heartbeat_at=BEAT)
CLAIM_AFTER = ClaimHolder(key=f"card:{MILESTONE}", run_id=OTHER_RUN, pid=4242, host="box", heartbeat_at=BEAT)
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
LEFTOVER = f"{OTHER_RUN}/{MILESTONE}/done"
RUN_END_KEY = f"{RUN_ID}/{MILESTONE}/run-end:{TOKEN}"
RELAUNCH = f"unlit run --story {A} --branch-prefix {PREFIX} --base-branch main"
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
STOPPED_AT_IMPLEMENT = SubtaskDrive("stopped", before_phase="implement")
CANCEL_A1 = compose_canceled(run_id=RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=RELAUNCH)
ESCALATION_A1 = compose_escalated(
    run_id=RUN_ID, card_id=A1, token=TOKEN, failed_phase="review", detail="gave up", reason=None,
)
DONE_A1 = compose_done(run_id=RUN_ID, card_id=A1, results={}, branch=A1_BRANCH, resumed_at=None)
DONE_A2 = compose_done(run_id=RUN_ID, card_id=A2, results={}, branch=A2_BRANCH, resumed_at=None)
ESCALATION = {"level": 0, "story": A, "subtask": A1, "failed_phase": "review", "detail": "gave up"}
ORDERED = frozenset({
    "hold", "record_run", "pending_comments", "set_card_status", "supervisors", "controlled", "closed",
    "enqueue_comment", "mark_comment_posted", "release",
})

CLEAN = {
    "done": True,
    "run_id": RUN_ID,
    "levels": [{"level": 0, "stories": [A]}],
    "completed": [A1, A2],
    "tips": [{"story": A, "tip": A2_BRANCH}],
    "warnings": [],
}
CANCELED = {
    "canceled": True,
    "run_id": RUN_ID,
    "stopped": [{"story": A, "subtask": A1, "before_phase": "implement"}],
    "completed": [],
    "pending": [],
    "warnings": [],
}
PAUSED = {
    "paused": True,
    "run_id": RUN_ID,
    "stopped": [{"story": A, "subtask": A1, "before_phase": None}],
    "completed": [],
    "pending": [],
    "warnings": [],
    "resume": f"unlit resume {RUN_ID}",
}
ESCALATED_REPORT = {
    "escalated": True,
    "run_id": RUN_ID,
    "level": 0,
    "story": A,
    "subtask": A1,
    "failed_phase": "review",
    "detail": "gave up",
    "warnings": [],
}
CANCELED_WITH_AN_ESCALATION = {
    "canceled": True,
    "run_id": RUN_ID,
    "stopped": [],
    "completed": [],
    "pending": [],
    "warnings": [],
    "escalations": [ESCALATION],
}
INTEGRATED = {"branch": INTEGRATION, "worktree": str(INTEGRATION_WORKTREE), "merged": [A, B], "resolved": []}
MILESTONE_CLEAN = {
    "done": True,
    "run_id": MILESTONE_RUN_ID,
    "levels": [{"level": 0, "stories": [A, B]}],
    "completed": [A1, A2, B1],
    "tips": [{"story": A, "tip": A2_BRANCH}, {"story": B, "tip": B1_BRANCH}],
    "warnings": [],
    "integrated": INTEGRATED,
}
CLEAN_ORDER = frozenset({
    "hold", "record_run", "controlled", "drive", "mark_comment_posted", "closed", "merge_tip", "verify_suite", "release",
})
HANG_GUARD = 30.0
CONFLICT = TipMerge(conflict=True, already_merged=False, files=("src/app.py",))
GAVE_UP = WalkEnd("escalated", "resolve", "could not finish the merge")
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
INTEGRATE_NAMES = frozenset({"integrations", "merge_tip", "verify_suite"})
TURNS = 20
C = a_plan_id(3)
DEAD_LEASE = LeaseHolder(run_id=MILESTONE_RUN_ID, pid=4141, host="old-box", heartbeat_at=NOW - timedelta(minutes=5))
TOOK_OVER = {"pid": 4141, "host": "old-box", "heartbeat_at": (NOW - timedelta(minutes=5)).isoformat()}
ORPHAN = an_attempt(1, "started")
INTERRUPTED_A1 = SubtaskRun(
    card_id=A1, branch=A1_BRANCH, base_branch="main", status="escalated", worktree_path=worktree_for(ROOT, A1_BRANCH),
    phases=[PhaseRun(name="review", kind="agent", status="started", attempts=[ORPHAN])],
)
INTERRUPTED_A = StoryRun(card_id=A, title="Story 1", level=0, status="escalated", subtasks=[INTERRUPTED_A1])
TURN_A1 = a_checkpoint(A1, 4, "turn", phase="review", digest=TASK_DIGEST, run_id=MILESTONE_RUN_ID)


class CountingSlots(asyncio.Semaphore):
    def __init__(self) -> None:
        super().__init__(1)
        self.acquired = 0

    async def acquire(self) -> Literal[True]:
        self.acquired += 1
        return await super().acquire()


def requesting(command: Command, answer: SubtaskDrive) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        stop.request(command)
        return answer

    return drive


def board_back(rig: Rig) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        rig.board.lock_error = None
        return SubtaskDrive("done")

    return drive


def refused(key: str, attempt: int, card: str = MILESTONE) -> str:
    return f"board comment {key} on card {card} not posted (attempt {attempt} of 3), will retry: the board lock is busy"


def a_stale_rig() -> Rig:
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, subtask_status="done")
    return rig


class HeldMerge(FakeWorkflowSteps):
    def __init__(self, journal: list[tuple], merges: Mapping[str, TipMerge]) -> None:
        super().__init__(journal=journal, merges=merges)
        self.entered = threading.Event()
        self.go = threading.Event()

    def merge_tip(self, repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge:
        answer = super().merge_tip(repo_dir, worktree, integration_branch, base_branch, tip)
        self.entered.set()
        self.go.wait()
        return answer


def done_on(card_id: str, branch: str, run_id: str = MILESTONE_RUN_ID) -> Comment:
    return compose_done(run_id=run_id, card_id=card_id, results={}, branch=branch, resumed_at=None)


def a_capped_milestone_run(cap: int | None, stories: Sequence[StoryRun] = ()) -> Run:
    run = a_recorded_milestone_run(stories)
    check = None if cap is None else CheckConfig(commands=["c"], max_fixes=cap)
    return run.model_copy(update={"config": run.config.model_copy(update={"check": check})})


def rows_before_the_first_drive(rig: Rig) -> dict[str, str]:
    found: dict[str, str] = {}
    for entry in rig.journal:
        if entry[0] == "drive":
            return found
        if entry[0] == "record_story":
            found[entry[1].card_id] = entry[1].status
        elif entry[0] == "record_subtask":
            found[entry[2].card_id] = entry[2].status
    return found


def test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending():
    rig = a_rig()
    pre = rig.preflight()
    before = len(rig.journal)

    with rig.engine().recorded(pre) as recorded:
        inside = rig.journal[before:]

    story_row = StoryRun(card_id=A, title="Story 1", level=0, status="pending", tip_branch=A2_BRANCH)
    a1_row = SubtaskRun(
        card_id=A1, branch=A1_BRANCH, base_branch="main", status="pending", worktree_path=worktree_for(ROOT, A1_BRANCH),
    )
    a2_row = SubtaskRun(
        card_id=A2, branch=A2_BRANCH, base_branch=A1_BRANCH, status="pending",
        worktree_path=worktree_for(ROOT, A2_BRANCH),
    )
    assert inside == [
        ("hold", RUN_ID, tuple(pre.keys)),
        ("record_run", pre.run_record),
        ("record_story", story_row),
        ("record_subtask", A, a1_row),
        ("record_subtask", A, a2_row),
    ]
    assert (
        recorded.run_id, recorded.token, recorded.rows, recorded.checkpoints, rig.built, rig.outbox.calls,
        rig.driven(), rig.journal[-1],
    ) == (RUN_ID, TOKEN, {A: (story_row, {A1: a1_row, A2: a2_row})}, None, [], [], [], ("release", TOKEN))


def test_a_fresh_run_takes_over_nothing_and_reports_no_resume_even_over_a_displaced_lease():
    rig = a_milestone_rig()
    rig.records.displaced = DEAD_LEASE
    pre = rig.milestone_preflight()
    engine = rig.engine()

    async def whole() -> tuple[object, dict]:
        with engine.recorded(pre) as recorded:
            return recorded.took_over, await engine.run(pre, recorded)

    took_over, report = asyncio.run(whole())

    assert (took_over, list(report.items())) == (None, list(MILESTONE_CLEAN.items()))


@pytest.mark.parametrize("refusal, error, cause, message", [
    pytest.param(LIVE_LEASE, RunIsLiveError, LeaseHeldError,
                 f"run {RUN_ID} is still running in pid 4242 on box (heartbeat 12s ago); wait for it to exit, or"
                 f" `unlit status {RUN_ID}`",
                 id="lease-held"),
    pytest.param(CLAIM_AFTER, ClaimedError, ClaimHeldError,
                 f"card {MILESTONE} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for"
                 f" it, or `unlit pause {OTHER_RUN}`",
                 id="claim-taken"),
])
def test_recorded_refuses_on_entry_with_nothing_written(refusal, error, cause, message):
    rig = a_rig()
    rig.records.refusal = refusal
    pre = rig.preflight()
    before = len(rig.journal)

    with pytest.raises(error) as raised, rig.engine().recorded(pre):
        pass

    assert (str(raised.value), type(raised.value.__cause__), rig.journal[before:], rig.built, rig.outbox.calls) == (
        message, cause, [("hold", RUN_ID, tuple(pre.keys))], [], [],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("the block failed"), id="runtime-error"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_an_exception_inside_recorded_propagates_and_releases_the_hold(raised):
    rig = a_rig()
    pre = rig.preflight()

    with pytest.raises(type(raised)) as caught, rig.engine().recorded(pre):
        raise raised

    assert (caught.value, rig.journal[-1], [run.status for run in rig.runs()]) == (raised, ("release", TOKEN), ["started"])


def test_a_clean_run_flushes_rerolls_and_drives_before_it_records_and_comments():
    rig = a_stale_rig()

    rig.run_engine()

    assert (rig.timeline(ORDERED), ("set_card_status", ROOT, A2, "done") in rig.journal, rig.runs()[-1].status) == (
        [
            "hold", "record_run", "pending_comments", "set_card_status", "supervisors", "controlled", "closed",
            "record_run", "enqueue_comment", "pending_comments", "mark_comment_posted", "release",
        ],
        True,
        "done",
    )


@pytest.mark.parametrize("drive, controls, status, report, lanes, cancels", [
    pytest.param(requesting("cancel", STOPPED_AT_IMPLEMENT), (), "canceled", CANCELED, [], [CANCEL_A1], id="canceled"),
    pytest.param(None, ("pause",), "stopped", PAUSED, [], [], id="paused"),
    pytest.param(ESCALATED, (), "escalated", ESCALATED_REPORT, [ESCALATION_A1], [], id="escalated"),
    pytest.param(requesting("pause", ESCALATED), (), "escalated", {**ESCALATED_REPORT, "control": "pause"},
                 [ESCALATION_A1], [], id="escalated-under-pause"),
    pytest.param(requesting("cancel", ESCALATED), (), "canceled", CANCELED_WITH_AN_ESCALATION, [ESCALATION_A1], [],
                 id="cancel-with-an-escalated-lane"),
    pytest.param(None, (), "done", CLEAN, [DONE_A1, DONE_A2], [], id="clean"),
])
def test_a_story_run_ends(drive, controls, status, report, lanes, cancels):
    rig = a_rig()
    if drive is not None:
        rig.driver.drives[A1] = drive
    rig.records.controls = controls

    answer = rig.run_engine()

    assert (list(answer.items()), rig.runs()[-1].status, rig.posts()) == (
        list(report.items()), status,
        [post(comment) for comment in [*lanes, *cancels]] + [post(run_end(report, story_id=A))],
    )


def test_the_cancel_comment_names_the_branch_of_the_recorded_row():
    rig = a_rig()
    rig.driver.drives[A1] = requesting("cancel", STOPPED_AT_IMPLEMENT)
    pre = rig.preflight()
    engine = rig.engine()

    async def moved() -> dict:
        with engine.recorded(pre) as recorded:
            story_row, subtask_rows = recorded.rows[A]
            elsewhere = {**subtask_rows, A1: subtask_rows[A1].model_copy(update={"branch": "m3/elsewhere"})}
            return await engine.run(pre, replace(recorded, rows={A: (story_row, elsewhere)}))

    asyncio.run(moved())

    assert rig.posts()[0] == post(compose_canceled(
        run_id=RUN_ID, card_id=A1, before_phase="implement", branch="m3/elsewhere", relaunch=RELAUNCH,
    ))


def test_a_stale_story_is_rerolled_and_its_warning_reported():
    rig = a_stale_rig()
    rig.steps.status_failures[A2] = CardStatusError("the board refused the rollup")

    report = rig.run_engine()

    assert (report["done"], report["warnings"], rig.runs()[-1].status) == (
        True, [f"could not re-roll stale story {A} through subtask {A2}: the board refused the rollup"], "done",
    )


def test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on():
    rig = a_rig()
    rig.outbox.seed(run_id=OTHER_RUN, card_id=MILESTONE, key=LEFTOVER, body="left over", now=EARLIER)
    rig.board.lock_error = LOCK_BUSY
    rig.driver.drives[A1] = board_back(rig)

    report = rig.run_engine()

    assert (report["warnings"], report["completed"], rig.runs()[-1].status, [write[1:3] for write in rig.posts()]) == (
        [refused(LEFTOVER, 1)], [A1, A2], "done",
        [(A1, DONE_A1.body), (A2, DONE_A2.body), (MILESTONE, "left over"), (MILESTONE, run_end(report).body)],
    )


def test_a_refused_run_end_comment_is_one_more_warning():
    rig = a_rig()
    rig.board.lock_error = LOCK_BUSY

    report = rig.run_engine()

    assert (list(report.items()), rig.runs()[-1].status, rig.posts()) == (
        list({**CLEAN, "warnings": [
            refused(DONE_A1.key, 1, A1), refused(DONE_A2.key, 1, A2), refused(RUN_END_KEY, 1),
        ]}.items()), "done", [],
    )


def test_the_warnings_are_one_list_start_flush_lanes_then_comments():
    rig = a_rig()
    rig.outbox.seed(run_id=OTHER_RUN, card_id=MILESTONE, key=LEFTOVER, body="left over", now=EARLIER)
    rig.board.lock_error = LOCK_BUSY
    rig.driver.drives[A1] = SubtaskDrive("done", warnings=("w1",))

    report = rig.run_engine()

    assert report["warnings"] == [
        refused(LEFTOVER, 1), "w1", refused(DONE_A1.key, 1, A1), refused(DONE_A2.key, 1, A2), refused(LEFTOVER, 2),
        refused(RUN_END_KEY, 1),
    ]


@pytest.mark.parametrize("where, raised", [
    pytest.param("factory", RuntimeError("no launcher"), id="the-supervisor-factory-raises"),
    pytest.param("lane", KeyboardInterrupt(), id="a-lanes-keyboard-interrupt"),
    pytest.param("lane", Killed(), id="a-lanes-plain-base-exception"),
])
def test_the_lanes_raising_leaves_no_final_row_and_no_comment(where, raised):
    rig = a_rig()
    if where == "factory":
        rig.factory_error = raised
    else:
        rig.driver.drives[A1] = raised

    with pytest.raises(type(raised)) as caught:
        rig.run_engine()

    assert (
        caught.value, [run.status for run in rig.runs()], [name for name, _key, _witnessed in rig.outbox.calls],
        rig.posts(), rig.journal[-1],
    ) == (raised, ["started"], ["pending_comments"], [], ("release", TOKEN))


def test_slots_given_are_the_supervisors_slots():
    rig = a_rig()
    slots = CountingSlots()

    report = rig.run_engine(slots=slots)

    assert (slots.acquired, report["completed"]) == (1, [A1, A2])


@pytest.mark.parametrize("missing", ["task", "integrate"])
def test_construction_refuses_digests_missing_a_workflow(missing):
    rig = a_rig()
    digests = {name: digest for name, digest in DIGESTS.items() if name != missing}

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        rig.engine(digests_by_run(digests))

    assert (str(caught.value), rig.journal, rig.outbox.calls) == (f"no digest given for workflow {missing!r}", [], [])


def test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last():
    rig = a_milestone_rig()

    report = rig.run_engine(rig.milestone_preflight())

    assert list(report.items()) == list(MILESTONE_CLEAN.items())
    assert rig.timeline(CLEAN_ORDER) == [
        "hold", "record_run", "controlled", "drive", "mark_comment_posted", "drive", "mark_comment_posted", "drive",
        "mark_comment_posted", "closed", "merge_tip", "merge_tip", "verify_suite", "record_run", "mark_comment_posted",
        "release",
    ]
    assert rows_before_the_first_drive(rig) == {A: "started", A1: "started", A2: "pending", B: "pending", B1: "pending"}
    assert ([run.status for run in rig.runs()], rig.journal[-1]) == (["started", "done"], ("release", TOKEN))


def test_a_milestone_run_with_nothing_left_still_integrates_once():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, status="done")
    rig.steps.merges[A2_BRANCH] = CLEAN_MERGE

    report = rig.run_engine(rig.milestone_preflight())

    assert (
        report["levels"], report["completed"], report["integrated"]["merged"], rig.driven(),
        rig.names(frozenset({"integrations", "verify_suite"})), rig.runs()[-1].status,
    ) == ([], [], [A], [], ["integrations", "verify_suite"], "done")


def test_the_engine_hands_the_runs_checker_to_integrate():
    checked = a_milestone_rig()
    checked.run_engine(checked.milestone_preflight(checks=CheckConfig(commands=["c"])))
    unchecked = a_milestone_rig()
    unchecked.run_engine(unchecked.milestone_preflight())

    kept = frozenset({"merge_tip", "check", "verify_suite"})
    assert (
        checked.names(kept), [entry for entry in checked.journal if entry[0] == "check"], checked.runs()[-1].status,
        unchecked.names(kept), unchecked.runs()[-1].status,
    ) == (
        ["merge_tip", "merge_tip", "check", "verify_suite"], [("check", INTEGRATION_WORKTREE, CheckConfig(commands=["c"]))],
        "done", ["merge_tip", "merge_tip", "verify_suite"], "done",
    )


@pytest.mark.parametrize("merges, ends, verdict, story, files, detail", [
    pytest.param({A2_BRANCH: CONFLICT}, [GAVE_UP], SuiteVerdict("verified"), A, ["src/app.py"],
                 integrate_resolver_detail(A2_BRANCH, INTEGRATION, INTEGRATION_WORKTREE, GAVE_UP), id="conflict"),
    pytest.param({}, [], SuiteVerdict("failed", RED), None, [],
                 final_verification_failure(INTEGRATION_WORKTREE, SuiteVerdict("failed", RED)),
                 id="final-verification"),
])
def test_an_integrate_escalation_records_escalated_and_reports_its_payload(merges, ends, verdict, story, files, detail):
    rig = a_milestone_rig()
    rig.steps.merges.update(merges)
    rig.steps.verdict = verdict
    rig.integrate_ends = ends

    report = rig.run_engine(rig.milestone_preflight())

    expected = {
        "escalated": True, "phase": "integrate", "story": story, "files": files, "detail": detail,
        "run_id": MILESTONE_RUN_ID, "warnings": [],
    }
    end = run_end(expected, total=3, run_id=MILESTONE_RUN_ID)
    assert (list(report.items()), rig.runs()[-1].status, rig.posts()[-1]) == (
        list(expected.items()), "escalated", post(end),
    )
    assert any(line.startswith("integrate failed at integrate") for line in end.body.splitlines())


@pytest.mark.parametrize("drive, controls", [
    pytest.param(requesting("cancel", STOPPED_AT_IMPLEMENT), (), id="canceled"),
    pytest.param(None, ("pause",), id="paused"),
    pytest.param(ESCALATED, (), id="escalated"),
])
def test_integrate_is_never_reached_by_a_cancel_a_pause_or_an_escalated_lane(drive, controls):
    rig = a_milestone_rig()
    if drive is not None:
        rig.driver.drives[A1] = drive
    rig.records.controls = controls

    report = rig.run_engine(rig.milestone_preflight())

    assert (rig.names(INTEGRATE_NAMES), "integrated" in report) == ([], False)


def test_a_story_run_never_builds_integrate():
    rig = a_milestone_rig()

    report = rig.run_engine()

    assert (rig.names(INTEGRATE_NAMES), "integrated" in report, report["done"]) == ([], False, True)


@pytest.mark.parametrize("where", ["factory", "integrate"])
def test_an_integrate_that_raises_propagates_with_no_final_row_or_comment_and_releases(where):
    rig = a_milestone_rig()
    raised = RuntimeError("integrate fell over")
    if where == "factory":
        rig.integration_error = raised
    else:
        rig.steps.merges[A2_BRANCH] = raised

    with pytest.raises(RuntimeError) as caught:
        rig.run_engine(rig.milestone_preflight())

    assert (caught.value, [run.status for run in rig.runs()], [write[1] for write in rig.posts()], rig.journal[-1]) == (
        raised, ["started"], [A1, A2, B1], ("release", TOKEN),
    )


@pytest.mark.parametrize("arrange, raised", [
    pytest.param(lambda rig: None, None, id="clean"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: ESCALATED}), None, id="escalated"),
    pytest.param(lambda rig: setattr(rig.records, "controls", ("pause",)), None, id="paused"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("cancel", STOPPED_AT_IMPLEMENT)}), None,
                 id="canceled"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: Killed()}), Killed, id="lanes-raise"),
    pytest.param(lambda rig: rig.steps.merges.update({A2_BRANCH: RuntimeError("git fell over")}), RuntimeError,
                 id="integrate-raises"),
    pytest.param(lambda rig: setattr(rig, "integration_error", KeyboardInterrupt()), KeyboardInterrupt,
                 id="keyboard-interrupt"),
])
def test_the_hold_is_released_on_every_exit(arrange, raised):
    rig = a_milestone_rig()
    arrange(rig)

    with pytest.raises(raised) if raised is not None else nullcontext():
        rig.run_engine(rig.milestone_preflight())

    assert (rig.names(frozenset({"hold", "release"})), rig.journal[-1]) == (["hold", "release"], ("release", TOKEN))


def test_a_cancel_during_integrate_waits_for_its_thread_before_the_hold_is_released():
    rig = a_milestone_rig()
    steps = HeldMerge(rig.journal, {A2_BRANCH: CLEAN_MERGE, B1_BRANCH: CLEAN_MERGE})
    rig.steps = steps
    pre = rig.milestone_preflight()
    engine = rig.engine()

    async def whole() -> dict:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded)

    async def cancelled_mid_merge() -> tuple[bool, bool]:
        task = asyncio.create_task(whole())
        await asyncio.to_thread(steps.entered.wait)
        task.cancel()
        for _ in range(TURNS):
            await asyncio.sleep(0)
        held = (task.done(), ("release", TOKEN) in rig.journal)
        steps.go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return held

    held = asyncio.run(cancelled_mid_merge())

    assert held == (False, False)
    assert rig.names(frozenset({"merge_tip", "verify_suite", "record_run", "release"})) == [
        "record_run", "merge_tip", "merge_tip", "verify_suite", "release",
    ]
    assert [write[1] for write in rig.posts()] == [A1, A2, B1]


def test_a_cancel_during_integrate_aborts_its_resolver_before_the_hold_is_released():
    rig = a_milestone_rig()
    rig.steps.merges[A2_BRANCH] = CONFLICT
    entered, aborted = threading.Event(), threading.Event()
    seen: list[bool] = []

    class Resolving(FakeSubtaskWalker):
        def walk_integrate(self, **given: Any) -> WalkEnd:
            stop = given["stop"]
            if stop is not None:
                stop.on_abort(aborted.set)
            entered.set()
            seen.append(aborted.wait(HANG_GUARD))
            rig.journal.append(("resolver returned",))
            return GAVE_UP

    rig.integrations = lambda run: IntegrationService(rig.steps, Resolving((), rig.journal), rig.records)
    pre = rig.milestone_preflight()
    engine = rig.engine()

    async def whole() -> dict:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded)

    async def cancelled_mid_resolve() -> None:
        task = asyncio.create_task(whole())
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(cancelled_mid_resolve())

    assert seen == [True]
    assert rig.names(frozenset({"resolver returned", "release"})) == ["resolver returned", "release"]


@pytest.mark.parametrize("status, message", [
    pytest.param(
        "canceled", f"run {MILESTONE_RUN_ID} was canceled; start new work with unlit run --milestone", id="reset",
    ),
    pytest.param(
        "done", f"run {MILESTONE_RUN_ID} finished; start new work with unlit run --milestone", id="finished",
    ),
])
def test_a_resumed_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written(status, message):
    rig = a_milestone_rig()
    run = a_recorded_milestone_run()
    pre = rig.resumed_preflight(run)
    rig.records.held_runs = {run.id: run.model_copy(update={"status": status})}

    with pytest.raises(NotResumableError) as caught, rig.engine().recorded(pre):
        pass

    assert str(caught.value) == message
    assert rig.names(frozenset({"hold", "release", "record_run", "record_story", "record_subtask", "refresh_repository"})) == [
        "hold", "release",
    ]


def test_the_supervisor_factory_gets_the_run_row_and_a_poster_bound_to_the_run_and_token():
    rig = a_milestone_rig()
    pre = rig.milestone_preflight()

    rig.run_engine(pre)

    assert (rig.built, [(poster.run_id, poster.token) for poster in rig.posters]) == (
        [pre.run_record], [(MILESTONE_RUN_ID, TOKEN)],
    )


def test_a_clean_run_leaves_a_done_comment_per_subtask_and_a_run_end_comment():
    rig = a_milestone_rig()

    report = rig.run_engine(rig.milestone_preflight())

    assert rig.posts() == [
        post(done_on(A1, A1_BRANCH)), post(done_on(A2, A2_BRANCH)), post(done_on(B1, B1_BRANCH)),
        post(run_end(report, total=3, run_id=MILESTONE_RUN_ID)),
    ]
    assert any(line == f"integrated: {INTEGRATION}" for line in rig.posts()[-1][2].splitlines())


@pytest.mark.parametrize("lock, expected", [
    pytest.param(None, lambda escalation, end: ([post(escalation), post(end)], []), id="posted"),
    pytest.param(LOCK_BUSY, lambda escalation, end: ([], [refused(escalation.key, 1, A1), refused(end.key, 1)]),
                 id="refused"),
])
def test_an_escalated_lane_comments_only_its_subtask_and_the_milestone(lock, expected):
    rig = a_milestone_rig()
    rig.driver.drives[A1] = ESCALATED
    rig.board.lock_error = lock

    report = rig.run_engine(rig.milestone_preflight())

    escalation = compose_escalated(
        run_id=MILESTONE_RUN_ID, card_id=A1, token=TOKEN, failed_phase="review", detail="gave up", reason=None,
    )
    end = run_end(report, total=3, run_id=MILESTONE_RUN_ID)
    assert (rig.posts(), report["warnings"]) == expected(escalation, end)


def test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)
    pre = rig.resumed_preflight(a_recorded_milestone_run([INTERRUPTED_A]))
    before = len(rig.journal)

    with rig.engine().recorded(pre) as recorded:
        inside = rig.journal[before:]

    assert [entry[0] for entry in inside] == [
        "hold", "refresh_repository", "record_run", "record_story", "record_subtask", "record_subtask",
        "record_story", "record_subtask", "record_attempt", "record_subtask",
    ]
    assert (inside[0], inside[1], inside[2]) == (
        ("hold", MILESTONE_RUN_ID, tuple(pre.keys)), ("refresh_repository", ROOT), ("record_run", pre.run_record),
    )
    assert inside[-2:] == [
        ("record_attempt", A, A1, "review", ORPHAN.model_copy(update={"status": "harness_error"})),
        ("record_subtask", A, INTERRUPTED_A1.model_copy(update={"status": "started"})),
    ]
    assert (recorded.checkpoints, recorded.took_over, rig.journal[-1]) == ({A1: TURN_A1}, None, ("release", TOKEN))


def test_a_resume_reads_the_checkpoints_of_its_own_run_with_nothing_held():
    rig = a_milestone_rig()
    closed_by_another_run = a_checkpoint(A1, 9, "done", digest=TASK_DIGEST, run_id="20260101T000000Z-0000beef")
    rig.records.checkpoints = (TURN_A1, closed_by_another_run)
    pre = rig.resumed_preflight(a_recorded_milestone_run([INTERRUPTED_A]))
    reads: list[tuple[str, str, bool, bool]] = []
    answer = rig.records.run_checkpoint

    def watched(run_id: str, card_id: str, *, turn_only: bool = False):
        reads.append((run_id, card_id, turn_only, rig.records.holding))
        return answer(run_id, card_id, turn_only=turn_only)

    rig.records.run_checkpoint = watched

    with rig.engine().recorded(pre) as recorded:
        pass

    assert recorded.checkpoints == {A1: TURN_A1}
    assert (MILESTONE_RUN_ID, A1, False, False) in reads
    assert [entry for entry in reads if entry[0] != MILESTONE_RUN_ID or entry[3]] == []


@pytest.mark.parametrize("checkpoint", [
    pytest.param(a_checkpoint(A1, 4, "turn", phase="review", digest="task-digest-0", run_id=MILESTONE_RUN_ID),
                 id="task"),
    pytest.param(a_checkpoint(f"base-{C}", 2, "turn", phase="resolve", workflow="integrate",
                              digest="integrate-digest-0", run_id=MILESTONE_RUN_ID), id="integrate-resolver"),
])
def test_a_stale_checkpoint_refuses_the_resume_before_the_hold(checkpoint):
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A, B])
    rig.records.checkpoints = (checkpoint,)
    pre = rig.resumed_preflight(a_recorded_milestone_run())
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError), rig.engine().recorded(pre):
        pass

    assert (rig.journal[before:], rig.outbox.calls, rig.built) == ([], [], [])


def test_a_resume_of_a_live_run_is_refused_before_git():
    rig = a_milestone_rig()
    rig.records.refusal = LeaseHolder(run_id=MILESTONE_RUN_ID, pid=4242, host="box", heartbeat_at=BEAT)
    pre = rig.resumed_preflight(a_recorded_milestone_run())
    before = len(rig.journal)

    with pytest.raises(RunIsLiveError) as raised, rig.engine().recorded(pre):
        pass

    assert (type(raised.value.__cause__), rig.journal[before:]) == (
        LeaseHeldError, [("hold", MILESTONE_RUN_ID, tuple(pre.keys))],
    )


def test_a_failed_refresh_on_resume_propagates_with_nothing_recorded_and_the_hold_released():
    rig = a_milestone_rig()
    failure = WorkflowStepError("fetch failed")
    rig.steps.refreshed = failure
    pre = rig.resumed_preflight(a_recorded_milestone_run())
    before = len(rig.journal)

    with pytest.raises(WorkflowStepError) as raised, rig.engine().recorded(pre):
        pass

    assert (raised.value, rig.journal[before:]) == (
        failure, [("hold", MILESTONE_RUN_ID, tuple(pre.keys)), ("refresh_repository", ROOT), ("release", TOKEN)],
    )


@pytest.mark.parametrize("arrange", [
    pytest.param(lambda rig: None, id="clean"),
    pytest.param(lambda rig: setattr(rig.records, "controls", ("pause",)), id="paused"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("cancel", STOPPED_AT_IMPLEMENT)}), id="canceled"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: ESCALATED}), id="escalated"),
    pytest.param(lambda rig: setattr(rig.steps, "verdict", SuiteVerdict("failed", RED)), id="integrate-escalated"),
])
@pytest.mark.parametrize("displaced, reported", [
    pytest.param(None, None, id="a-free-lease"),
    pytest.param(DEAD_LEASE, TOOK_OVER, id="a-dead-lease"),
])
def test_a_resume_reports_resumed_and_took_over_on_every_shape(arrange, displaced, reported):
    rig = a_milestone_rig()
    arrange(rig)
    rig.records.displaced = displaced

    report = rig.run_engine(rig.resumed_preflight(a_recorded_milestone_run()))

    assert (report["resumed"], report.get("took_over"), "took_over" in report) == (True, reported, reported is not None)
    assert rig.posts()[-1] == post(run_end(report, total=3, run_id=MILESTONE_RUN_ID))


def test_a_resumed_lane_is_handed_the_validated_checkpoint():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)

    rig.run_engine(rig.resumed_preflight(a_recorded_milestone_run()))

    assert [(entry[1], entry[-1]) for entry in rig.driven()] == [(A1, TURN_A1), (A2, None), (B1, None)]


def test_construction_asks_the_digests_of_a_run_with_no_checker():
    rig = a_rig()

    def task_only_when_checked(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        return {"integrate": DIGESTS["integrate"]} if (cap, edits) == (None, None) else dict(DIGESTS)

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        rig.engine(task_only_when_checked)

    assert (str(caught.value), rig.journal, rig.outbox.calls) == ("no digest given for workflow 'task'", [], [])


def test_a_checked_resume_reads_its_checkpoints_against_the_digests_of_its_cap():
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A, B])
    turn = a_checkpoint(A1, 4, "turn", phase="review", digest=checked_task_digest(3), run_id=MILESTONE_RUN_ID)
    resolver = a_checkpoint(
        f"base-{C}", 2, "turn", phase="resolve", workflow="integrate", digest=DIGESTS["integrate"],
        run_id=MILESTONE_RUN_ID,
    )
    rig.records.checkpoints = (turn, resolver)
    pre = rig.resumed_preflight(a_capped_milestone_run(3))

    with rig.engine().recorded(pre) as recorded:
        pass

    assert recorded.checkpoints == {A1: turn, f"base-{C}": resolver}


@pytest.mark.parametrize("cap, digest", [
    pytest.param(3, TASK_DIGEST, id="a-checked-run-under-the-unchecked-digest"),
    pytest.param(None, checked_task_digest(2), id="an-unchecked-run-under-a-checked-digest"),
    pytest.param(3, checked_task_digest(2), id="a-checked-run-under-another-cap-s-digest"),
])
def test_a_checkpoint_of_another_cap_refuses_the_resume_before_the_hold(cap, digest):
    rig = a_milestone_rig()
    rig.records.checkpoints = (a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=MILESTONE_RUN_ID),)
    pre = rig.resumed_preflight(a_capped_milestone_run(cap))
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError), rig.engine().recorded(pre):
        pass

    assert (rig.journal[before:], rig.outbox.calls, rig.built) == ([], [], [])


@pytest.mark.parametrize("digest, continued", [
    pytest.param(checked_task_digest(2), True, id="under-its-cap-s-digest"),
    pytest.param(TASK_DIGEST, False, id="under-the-unchecked-digest"),
])
def test_a_fresh_checked_run_continues_only_an_open_checkpoint_of_its_cap(digest, continued):
    rig = a_rig()
    open_turn = a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=OTHER_RUN)
    rig.records.open_checkpoints[(A1, "task")] = open_turn

    rig.run_story(checks=CheckConfig(commands=["c"], max_fixes=2))

    assert [(entry[1], entry[-1]) for entry in rig.driven()] == [(A1, open_turn if continued else None), (A2, None)]


CAPPED = CheckConfig(commands=["c"], max_fixes=3)


def an_edited_milestone_run(cap: int | None = 3) -> Run:
    run = a_capped_milestone_run(cap)
    return run.model_copy(update={"config": run.config.model_copy(update={"task_edits": dict(EDITS)})})


@pytest.mark.parametrize("digest, continued", [
    pytest.param(edited_task_digest(3, EDITS), True, id="under-its-own-workflow-s-digest"),
    pytest.param(checked_task_digest(3), False, id="under-the-unedited-digest-of-its-cap"),
    pytest.param(TASK_DIGEST, False, id="under-the-digest-of-no-checker-and-no-edits"),
])
def test_the_lanes_get_the_digest_of_the_runs_own_workflow(digest, continued):
    rig = a_rig()
    asked = AskedDigests(rig.workflow_digests)
    rig.workflow_digests = asked
    open_turn = a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=OTHER_RUN)
    rig.records.open_checkpoints[(A1, "task")] = open_turn

    rig.run_engine(rig.preflight(checks=CAPPED, task_edits=EDITS))

    assert [(entry[1], entry[-1]) for entry in rig.driven()] == [(A1, open_turn if continued else None), (A2, None)]
    assert asked.calls == [(None, None), (3, EDITS)]


@pytest.mark.parametrize("digest, continued", [
    pytest.param(edited_task_digest(3, EDITS), True, id="under-its-own-workflow-s-digest"),
    pytest.param(checked_task_digest(3), False, id="under-the-unedited-digest-of-its-cap"),
])
def test_a_resume_reads_its_checkpoints_by_the_runs_own_workflow(digest, continued):
    rig = a_milestone_rig()
    asked = AskedDigests(rig.workflow_digests)
    turn = a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=MILESTONE_RUN_ID)
    rig.records.checkpoints = (turn,)
    pre = rig.resumed_preflight(an_edited_milestone_run())
    engine = rig.engine(asked)
    before = len(rig.journal)

    expected = nullcontext() if continued else pytest.raises(CheckpointMismatchError)
    with expected, engine.recorded(pre) as recorded:
        pass

    if continued:
        assert recorded.checkpoints == {A1: turn}
    else:
        assert (rig.journal[before:], rig.outbox.calls, rig.built) == ([], [], [])
    assert asked.calls == [(None, None), (3, EDITS)]


def test_recorded_edits_that_no_longer_resolve_refuse_the_resume():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)
    pre = rig.resumed_preflight(an_edited_milestone_run(None))
    engine = rig.engine(refusing_edits)
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError) as caught, engine.recorded(pre):
        pass

    assert str(caught.value) == (
        f"the workflow run {MILESTONE_RUN_ID!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work"
        " with unlit run --milestone"
    )
    assert (type(caught.value.__cause__), caught.value.__cause__.problems) == (InvalidWorkflowError, PROBLEMS)
    assert (rig.journal[before:], rig.outbox.calls, rig.built, rig.driven()) == ([], [], [], [])


def test_a_fresh_run_whose_edits_no_longer_resolve_drives_nothing():
    rig = a_rig()
    rig.workflow_digests = refusing_edits

    with pytest.raises(CheckpointMismatchError) as caught:
        rig.run_engine(rig.preflight(task_edits=EDITS))

    assert str(caught.value) == (
        f"the workflow run {RUN_ID!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work"
        " with unlit run --story"
    )
    assert type(caught.value.__cause__) is InvalidWorkflowError
    assert (rig.driven(), [run.status for run in rig.runs()], rig.posts(), rig.journal[-1]) == (
        [], ["started"], [], ("release", TOKEN),
    )


FAST = {"name": "fast", "remove": ["validate_plan"]}


@pytest.mark.parametrize("task_edits, workflow, flag", [
    pytest.param(FAST, "fast", " --workflow fast", id="a-named-flow"),
    pytest.param({"name": "task", "remove": ["validate_plan"]}, None, "", id="the-flow-task"),
    pytest.param(None, None, "", id="no-flow"),
])
def test_a_canceled_story_run_relaunches_its_own_flow(task_edits, workflow, flag):
    rig = a_rig()
    rig.driver.drives[A1] = requesting("cancel", STOPPED_AT_IMPLEMENT)

    rig.run_engine(rig.preflight(task_edits=task_edits))

    assert rig.posts() == [
        post(compose_canceled(
            run_id=RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=f"{RELAUNCH}{flag}",
        )),
        post(compose_run_end(
            run_id=RUN_ID, milestone_id=MILESTONE, token=TOKEN, payload={**CANCELED, "total": 2}, story_id=A,
            branch_prefix=PREFIX, base_branch="main", workflow=workflow,
        )),
    ]


def a_saved_repair(digest: str, reason: str = "turn", run_id: str = MILESTONE_RUN_ID) -> RunCheckpoint:
    return a_checkpoint("check", 5, reason, phase="fix", workflow="repair", digest=digest, run_id=run_id)


def test_a_checked_resume_reads_the_repair_walk_s_checkpoint_and_integrate_resumes_it():
    rig = a_milestone_rig()
    saved = a_saved_repair(repair_digest(3))
    rig.records.checkpoints = (saved,)
    rig.integrate_repairs.append(WalkEnd("done"))
    pre = rig.resumed_preflight(a_capped_milestone_run(3))

    with rig.engine().recorded(pre) as recorded:
        pass
    rig.run_engine(pre)

    repairs = [entry for entry in rig.journal if entry[0] == "walk_repair"]
    assert (recorded.repair_from, recorded.checkpoints) == (saved, {})
    assert ([entry[-1] for entry in repairs], "check" in rig.names(frozenset({"check"}))) == ([saved], False)
    assert rig.runs()[-1].status == "done"


@pytest.mark.parametrize("cap, saved, read", [
    pytest.param(None, a_saved_repair("repair-digest-2"), None, id="a-run-with-no-checker-reads-no-repair"),
    pytest.param(3, a_saved_repair(repair_digest(3), reason="done"), None, id="a-repair-saved-done-starts-fresh"),
    pytest.param(3, a_saved_repair(repair_digest(3), run_id=OTHER_RUN), None, id="another-run-s-repair-is-not-read"),
])
def test_a_resume_continues_only_its_own_open_repair_walk(cap, saved, read):
    rig = a_milestone_rig()
    rig.records.checkpoints = (saved,)
    pre = rig.resumed_preflight(a_capped_milestone_run(cap))

    with rig.engine().recorded(pre) as recorded:
        pass

    assert recorded.repair_from == read


def test_a_repair_checkpoint_of_another_cap_refuses_the_resume_before_the_hold():
    rig = a_milestone_rig()
    rig.records.checkpoints = (a_saved_repair(repair_digest(2)),)
    pre = rig.resumed_preflight(a_capped_milestone_run(3))
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError), rig.engine().recorded(pre):
        pass

    assert (rig.journal[before:], rig.built) == ([], [])


def test_a_resumed_story_run_reads_no_repair_walk_even_one_of_its_own_under_another_cap():
    rig = a_milestone_rig()
    rig.records.checkpoints = (a_saved_repair(repair_digest(2)),)
    run = a_capped_milestone_run(3)
    story_run = run.model_copy(update={"config": run.config.model_copy(update={"story_id": A})})
    pre = rig.resumed_preflight(story_run)

    with rig.engine().recorded(pre) as recorded:
        pass

    assert (pre.run_record.config.story_id, recorded.repair_from) == (A, None)
