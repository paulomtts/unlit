import asyncio
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from typing import Literal

import pytest

from tests.modules.runs.application.services.board_seeds import MILESTONE, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    NOW,
    ROOT,
    RUN_ID,
    TOKEN,
    A,
    Rig,
    a_bare_rig,
    a_rig,
    post,
    run_end,
)
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_done, compose_escalated
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardLockError,
    CardStatusError,
    ClaimedError,
    ClaimHeldError,
    LeaseHeldError,
    RunIsLiveError,
)
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SubtaskDrive

OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=12.9)
EARLIER = NOW - timedelta(hours=1)
LIVE_LEASE = LeaseHolder(run_id=RUN_ID, pid=4242, host="box", heartbeat_at=BEAT)
CLAIM_AFTER = ClaimHolder(key=f"card:{MILESTONE}", run_id=OTHER_RUN, pid=4242, host="box", heartbeat_at=BEAT)
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
LEFTOVER = f"{OTHER_RUN}/{MILESTONE}/done"
RUN_END_KEY = f"{RUN_ID}/{MILESTONE}/run-end:{TOKEN}"
RELAUNCH = f"unlit run --milestone {MILESTONE}"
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


@pytest.mark.parametrize("refusal, resumed, error, cause, message, holds", [
    pytest.param(LIVE_LEASE, False, RunIsLiveError, LeaseHeldError,
                 f"run {RUN_ID} is still running in pid 4242 on box (heartbeat 12s ago); wait for it to exit, or"
                 f" `unlit status {RUN_ID}`",
                 True, id="lease-held"),
    pytest.param(CLAIM_AFTER, False, ClaimedError, ClaimHeldError,
                 f"card {MILESTONE} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for"
                 f" it, or `unlit pause {OTHER_RUN}`",
                 True, id="claim-taken"),
    pytest.param(None, True, ValueError, type(None),
                 f"run {RUN_ID} is a resume: the recorded stage of a resume is not built",
                 False, id="resumed"),
])
def test_recorded_refuses_on_entry_with_nothing_written(refusal, resumed, error, cause, message, holds):
    rig = a_rig()
    rig.records.refusal = refusal
    pre = rig.preflight()
    if resumed:
        pre = replace(pre, resumed=pre.run_record)
    before = len(rig.journal)

    with pytest.raises(error) as raised, rig.engine().recorded(pre):
        pass

    held = [("hold", RUN_ID, tuple(pre.keys))] if holds else []
    assert (str(raised.value), type(raised.value.__cause__), rig.journal[before:], rig.built, rig.outbox.calls) == (
        message, cause, held, [], [],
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
        list(report.items()), status, [post(comment) for comment in [*lanes, *cancels]] + [post(run_end(report))],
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
    rig.outbox.enqueue_comment(run_id=OTHER_RUN, card_id=MILESTONE, key=LEFTOVER, body="left over", now=EARLIER)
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
    rig.outbox.enqueue_comment(run_id=OTHER_RUN, card_id=MILESTONE, key=LEFTOVER, body="left over", now=EARLIER)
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


def test_run_refuses_a_preflight_without_a_story():
    rig = a_rig()
    pre = rig.preflight()
    config = pre.run_record.config.model_copy(update={"story_id": None})
    milestone_run = replace(pre, run_record=pre.run_record.model_copy(update={"config": config}))

    with pytest.raises(ValueError, match="is a milestone run") as caught:
        rig.run_engine(milestone_run)

    assert (str(caught.value), rig.outbox.calls, rig.built, [run.status for run in rig.runs()], rig.journal[-1]) == (
        f"run {RUN_ID} is a milestone run: its Integrate is not built", [], [], ["started"], ("release", TOKEN),
    )


def test_slots_given_are_the_supervisors_slots():
    rig = a_rig()
    slots = CountingSlots()

    report = rig.run_engine(slots=slots)

    assert (slots.acquired, report["completed"]) == (1, [A1, A2])
