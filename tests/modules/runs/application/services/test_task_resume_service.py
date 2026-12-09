from collections.abc import Sequence
from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest

from tests.modules.runs.application.services.board_seeds import PREFIX
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    EDITS,
    NO_LONGER_RESOLVES,
    NOW,
    PROBLEMS,
    ROOT,
    TASK_DIGEST,
    TASK_RUN_ID,
    TOKEN,
    A,
    AskedDigests,
    Rig,
    a_recorded_task_run,
    a_rig,
    a_task_checkpoint,
    an_in_flight_subtask,
    checked_task_digest,
    edited_task_digest,
    post,
    refusing_edits,
)
from tests.modules.runs.builders import a_checkpoint, an_attempt
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_done, compose_escalated
from unlit.modules.runs.application.logic.resumed_run import resumed_run
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    BoardLockError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    SubtaskWalkError,
)
from unlit.modules.runs.domain.models import CheckConfig, PhaseRun, Run, RunConfig, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive

CLAIM = f"card:{A1}"
OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=5)
DEAD = LeaseHolder(run_id=TASK_RUN_ID, pid=7, host="old", heartbeat_at=NOW - timedelta(minutes=10))
LIVE = LeaseHolder(run_id=TASK_RUN_ID, pid=41, host="h", heartbeat_at=BEAT)
CLAIMED = ClaimHolder(key=CLAIM, run_id=OTHER_RUN, pid=41, host="h", heartbeat_at=BEAT)
CLAIMED_TEXT = (
    f"card {A1} is being driven by run {OTHER_RUN} (pid 41 on h, heartbeat 5s ago); wait for it, or"
    f" `unlit pause {OTHER_RUN}`"
)
LIVE_TEXT = (
    f"run {TASK_RUN_ID} is still running in pid 41 on h (heartbeat 5s ago); wait for it to exit, or"
    f" `unlit status {TASK_RUN_ID}`"
)
CHECKPOINT = a_task_checkpoint()
ORPHAN = an_attempt(1, "started")
PLAN = PhaseRun(name="plan", kind="agent", status="started", attempts=[ORPHAN])
A2_ROW = SubtaskRun(card_id=A2, branch=A2_BRANCH, base_branch="main", status="started")
DONE = SubtaskDrive("done")
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
FLUSH_WARNING = f"board comment k1 on card {A1} not posted (attempt 1 of 3), will retry: the board lock is busy"
POSTING_WARNINGS = [
    f"board comment k1 on card {A1} not posted (attempt 2 of 3), will retry: the board lock is busy",
    f"board comment {TASK_RUN_ID}/{A1}/done on card {A1} not posted (attempt 1 of 3), will retry: the board lock is busy",
]
FRESH = "start a fresh run with `unlit run --card`"
FAST = {"name": "fast", "remove": ["validate_plan"]}

ORDER = frozenset({
    "hold", "pending_comments", "record_attempt", "record_run", "record_story", "record_subtask", "drivers",
    "controlled", "drive", "closed", "release",
})


def a_resume_rig(checkpoints: Sequence[Any] = (CHECKPOINT,), drive: Any = DONE) -> Rig:
    rig = a_rig()
    rig.records.checkpoints = tuple(checkpoints)
    rig.driver.drives[A1] = drive
    return rig


def resume(rig: Rig, run: Run, commands: Sequence[str] = ()) -> dict[str, Any]:
    return rig.task_resumes().resume(run, root=ROOT, commands=commands)


def queue_a_leftover(rig: Rig) -> None:
    rig.outbox.seed(run_id=TASK_RUN_ID, card_id=A1, key="k1", body="leftover", now=NOW)


def stopped_when_requested(stop: StopSignal) -> SubtaskDrive:
    return SubtaskDrive("stopped", before_phase="review") if stop.requested else DONE


def test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint():
    rig = a_resume_rig(drive=SubtaskDrive("done", resumed_at="implement"))
    run = a_recorded_task_run([an_in_flight_subtask(phases=[PLAN])], config=RunConfig(verify=["uv run pytest"]))

    payload = resume(rig, run)

    resumed = run.stories[0].subtasks[0].model_copy(update={"status": "started"})
    drive = rig.driven()[0]
    assert rig.timeline(ORDER) == [
        "hold", "pending_comments", "record_attempt", "record_run", "record_story", "record_subtask", "drivers",
        "controlled", "drive", "closed", "record_run", "record_story", "record_subtask", "pending_comments", "release",
    ]
    assert (rig.journal[0], drive[3], drive[4], drive[5], drive[8], payload["resumed_from"]) == (
        ("hold", TASK_RUN_ID, (CLAIM,)), resumed, ROOT, ("uv run pytest",), CHECKPOINT, "implement",
    )


@pytest.mark.parametrize("config, commands, driven", [
    pytest.param(RunConfig(verify=["uv run pytest"]), (), (("uv run pytest",), False), id="recorded-suite"),
    pytest.param(RunConfig(verify=["uv run pytest"]), ("make test",), (("uv run pytest",), False),
                 id="passed-verify-differs"),
    pytest.param(RunConfig(allow_no_verification=True), (), ((), True), id="opted-out"),
])
def test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out(config, commands, driven):
    rig = a_resume_rig()

    resume(rig, a_recorded_task_run(config=config), commands)

    drive = rig.driven()[0]
    assert (drive[5], drive[6]) == driven


@pytest.mark.parametrize("lock_error, kept, commands, drive_warnings, warnings", [
    pytest.param(LOCK_BUSY, ["uv run pytest"], ("make test",), ("w1",),
                 [FLUSH_WARNING, "verification: kept from checkpoint: ['uv run pytest']", "w1", *POSTING_WARNINGS],
                 id="all-three"),
    pytest.param(LOCK_BUSY, None, (), (), [FLUSH_WARNING, *POSTING_WARNINGS], id="flush-fails"),
    pytest.param(None, ["uv run pytest"], ("uv run pytest",), (), [], id="same-verify"),
    pytest.param(None, ["uv run pytest"], (), (), [], id="no-verify"),
])
def test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s(
    lock_error, kept, commands, drive_warnings, warnings,
):
    rig = a_resume_rig([a_task_checkpoint(kept=kept)], SubtaskDrive("done", warnings=drive_warnings))
    queue_a_leftover(rig)
    rig.board.lock_error = lock_error

    payload = resume(rig, a_recorded_task_run(), commands)

    assert (payload["warnings"], len(rig.driven())) == (warnings, 1)


def test_a_refused_resume_with_a_differing_verify_answers_no_payload():
    rig = a_resume_rig([a_task_checkpoint(kept=["uv run pytest"], digest="old-digest")])

    with pytest.raises(CheckpointMismatchError):
        resume(rig, a_recorded_task_run(), ("make test",))

    assert rig.driven() == []


@pytest.mark.parametrize("checkpoint, drive, controls, statuses, resumed_from", [
    pytest.param(CHECKPOINT, SubtaskDrive("done", resumed_at="implement"), (),
                 {"run": "done", A: "done", A1: "done"}, "implement", id="done"),
    pytest.param(CHECKPOINT, ESCALATED, (), {"run": "escalated", A: "escalated", A1: "escalated"}, None,
                 id="escalated"),
    pytest.param(CHECKPOINT, stopped_when_requested, ("pause",), {"run": "stopped", A: "stopped", A1: "stopped"}, None,
                 id="paused"),
    pytest.param(CHECKPOINT, stopped_when_requested, ("cancel",), {"run": "canceled", A: "stopped", A1: "stopped"},
                 None, id="canceled"),
    pytest.param(a_task_checkpoint("parked", current=None, queue=["review"]), SubtaskDrive("done", resumed_at="review"),
                 (), {"run": "done", A: "done", A1: "done"}, "review", id="parked-checkpoint-to-done"),
])
def test_the_run_ends_as_the_walk_and_the_stop_say(checkpoint, drive, controls, statuses, resumed_from):
    rig = a_resume_rig([checkpoint], drive)
    rig.records.controls = controls

    payload = resume(rig, a_recorded_task_run())

    assert (rig.statuses(), payload["status"], payload["resumed_from"]) == (statuses, statuses["run"], resumed_from)


@pytest.mark.parametrize("checkpoints, error, message", [
    pytest.param(
        (), NotResumableError,
        f"card {A1} in run {TASK_RUN_ID!r} has no checkpoint to resume from: the run died before its first turn, or it"
        f" predates checkpoints; {FRESH}",
        id="no-checkpoint",
    ),
    pytest.param(
        (a_task_checkpoint("done", current=None),), NotResumableError,
        f"the newest checkpoint of card {A1} in run {TASK_RUN_ID!r} is 'done', so there is no turn to continue -- only"
        f" the final status write was lost; {FRESH} if the card still needs work",
        id="done",
    ),
    pytest.param(
        (a_task_checkpoint(digest="old-digest"),), CheckpointMismatchError,
        f"workflow changed since checkpoint: checkpoint #3 of card {A1} in run {TASK_RUN_ID!r} was saved under digest"
        f" old-digest, but workflow 'task' now has digest {TASK_DIGEST}; {FRESH}",
        id="changed-digest",
    ),
    pytest.param(
        (a_task_checkpoint("escalated", current=None),), NotResumableError,
        f"the newest checkpoint of card {A1} in run {TASK_RUN_ID!r} is 'escalated' with no turn left to run: a phase"
        f" escalated and ended the walk; {FRESH}",
        id="escalated-no-turn",
    ),
])
def test_a_refused_checkpoint_writes_nothing_under_the_released_hold(checkpoints, error, message):
    rig = a_resume_rig(checkpoints)
    queue_a_leftover(rig)

    with pytest.raises(error) as caught:
        resume(rig, a_recorded_task_run([an_in_flight_subtask(phases=[PLAN])]))

    assert (str(caught.value), rig.journal, rig.posts(), rig.outbox.rows["k1"].state) == (
        message, [("hold", TASK_RUN_ID, (CLAIM,)), ("release", TOKEN)], [], "pending",
    )


@pytest.mark.parametrize("subtasks, failing, claims, error, message", [
    pytest.param(
        [an_in_flight_subtask("done")], (), (), NotResumableError,
        f"run {TASK_RUN_ID!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up"
        f" (found: {A1}=done); `unlit status {TASK_RUN_ID}` shows the run as it stands",
        id="nothing-in-flight-done",
    ),
    pytest.param(
        [an_in_flight_subtask("escalated")], (), (), NotResumableError,
        f"run {TASK_RUN_ID!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up"
        f" (found: {A1}=escalated); `unlit status {TASK_RUN_ID}` shows the run as it stands; it has no verification"
        " suite, and a resume cannot add one to the walk it continues: start it again with"
        f" `unlit run --card {A1} --branch-prefix {PREFIX} --base-branch main --verify <command>`",
        id="nothing-in-flight-escalated",
    ),
    pytest.param(
        [an_in_flight_subtask(), A2_ROW], (), (), NotResumableError,
        f"run {TASK_RUN_ID!r} has 2 subtasks recorded 'started' or 'stopped' ({A1}, {A2}), and `resume` drives one"
        f" subtask the way `run --card` does; `unlit status {TASK_RUN_ID}` shows all of them",
        id="two-in-flight",
    ),
    pytest.param(None, (A1,), (), BoardError, f"card {A1} is failing", id="card-gone"),
    pytest.param(None, (A,), (), BoardError, f"card {A} is failing", id="parent-gone"),
    pytest.param(None, (), (CLAIMED,), ClaimedError, CLAIMED_TEXT, id="claimed"),
])
def test_a_refusal_before_the_hold_holds_and_writes_nothing(subtasks, failing, claims, error, message):
    rig = a_resume_rig()
    rig.board.failing.update(failing)
    rig.records.claims = claims

    with pytest.raises(error) as caught:
        resume(rig, a_recorded_task_run(subtasks))

    assert (str(caught.value), rig.journal) == (message, [])


@pytest.mark.parametrize("refusal, error, cause, message", [
    pytest.param(LIVE, RunIsLiveError, LeaseHeldError, LIVE_TEXT, id="lease"),
    pytest.param(CLAIMED, ClaimedError, ClaimHeldError, CLAIMED_TEXT, id="claim"),
])
def test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written(refusal, error, cause, message):
    rig = a_resume_rig()
    rig.records.refusal = refusal

    with pytest.raises(error) as caught:
        resume(rig, a_recorded_task_run())

    assert (str(caught.value), type(caught.value.__cause__), rig.journal) == (
        message, cause, [("hold", TASK_RUN_ID, (CLAIM,))],
    )


def test_a_displaced_dead_holder_is_reported_under_took_over():
    rig = a_resume_rig()
    rig.records.displaced = DEAD

    payload = resume(rig, a_recorded_task_run())

    assert (list(payload)[-1], payload["took_over"]) == (
        "took_over", {"pid": 7, "host": "old", "heartbeat_at": DEAD.heartbeat_at.isoformat()},
    )


def test_an_orphan_attempt_is_discarded_and_reported():
    rig = a_resume_rig()

    payload = resume(rig, a_recorded_task_run([an_in_flight_subtask(phases=[PLAN])]))

    marked = next(entry for entry in rig.journal if entry[0] == "record_attempt")
    assert (payload["discarded_attempts"], marked, rig.names({"record_attempt", "record_run"})[:2]) == (
        [{"phase": "plan", "n": 1}],
        ("record_attempt", A, A1, "plan", ORPHAN.model_copy(update={"status": "harness_error"})),
        ["record_attempt", "record_run"],
    )


@pytest.mark.parametrize("run, timeouts", [
    pytest.param(a_recorded_task_run(config=RunConfig(harness_timeout=600.0, harness_timeouts={"review": 900.0})),
                 (600.0, {"review": 900.0}), id="recorded-timeouts"),
    pytest.param(a_recorded_task_run(), (None, {}), id="no-timeout"),
    pytest.param(
        resumed_run(
            a_recorded_task_run(config=RunConfig(harness_timeout=600.0)), commands=(), allow_no_verification=False,
            launcher="direct", isolation_warning=None, harness_override=(120.0, {"plan": 300.0}),
        ),
        (120.0, {"plan": 300.0}),
        id="overridden",
    ),
])
def test_the_driver_is_built_from_the_started_record(run, timeouts):
    rig = a_resume_rig()

    resume(rig, run)

    built = rig.driven_from[0]
    assert (built.status, (built.config.harness_timeout, built.config.harness_timeouts), built == rig.runs()[0]) == (
        "started", timeouts, True,
    )


def test_a_drive_that_raises_releases_the_hold_and_leaves_the_started_rows():
    rig = a_resume_rig(drive=SubtaskWalkError("the walk refused"))

    with pytest.raises(SubtaskWalkError):
        resume(rig, a_recorded_task_run())

    assert (rig.names(ORDER), rig.statuses()) == (
        ["hold", "record_run", "record_story", "record_subtask", "drivers", "controlled", "drive", "release"],
        {"run": "started", A: "started", A1: "started"},
    )


def canceled_mid_walk(stop: StopSignal) -> SubtaskDrive:
    stop.request("cancel")
    return SubtaskDrive("stopped", before_phase="implement")


@pytest.mark.parametrize("drive, comments", [
    pytest.param(SubtaskDrive("done", resumed_at="plan"), [compose_done(
        run_id=TASK_RUN_ID, card_id=A1, results={}, branch=A1_BRANCH, resumed_at="plan",
    )], id="done"),
    pytest.param(ESCALATED, [compose_escalated(
        run_id=TASK_RUN_ID, card_id=A1, token=TOKEN, failed_phase="review", detail="gave up", reason=None,
    )], id="escalated"),
    pytest.param(canceled_mid_walk, [compose_canceled(
        run_id=TASK_RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH,
        relaunch=f"unlit run --card {A1} --branch-prefix {PREFIX} --base-branch main",
    )], id="canceled"),
    pytest.param(SubtaskDrive("stopped", before_phase="implement"), [], id="paused"),
])
def test_the_outcome_comment_is_posted_after_the_walk(drive, comments):
    rig = a_resume_rig(drive=drive)

    resume(rig, a_recorded_task_run())

    assert rig.posts() == [post(comment) for comment in comments]


@pytest.mark.parametrize("status, message", [
    pytest.param(
        "canceled", f"run {TASK_RUN_ID} was canceled; start new work with `unlit run --card`", id="reset",
    ),
    pytest.param(
        "done", f"run {TASK_RUN_ID} finished; start new work with `unlit run --card`", id="finished",
    ),
])
def test_a_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written(status, message):
    rig = a_resume_rig()
    run = a_recorded_task_run()
    rig.records.held_runs = {run.id: run.model_copy(update={"status": status})}

    with pytest.raises(NotResumableError) as caught:
        resume(rig, run)

    assert str(caught.value) == message
    assert (rig.journal, rig.driven()) == ([("hold", TASK_RUN_ID, (CLAIM,)), ("release", TOKEN)], [])



VERIFIABLE = RunConfig(verify=["uv run pytest"])
TURN = a_checkpoint(A1, 4, "turn", phase="review", digest=TASK_DIGEST, run_id=TASK_RUN_ID)
ENDED = a_checkpoint(A1, 5, "escalated", digest=TASK_DIGEST, run_id=TASK_RUN_ID)


def an_escalated_run() -> Run:
    return a_recorded_task_run([an_in_flight_subtask("escalated")], status="escalated", config=VERIFIABLE)


@pytest.mark.parametrize("checkpoints", [
    pytest.param((TURN, ENDED), id="an escalation ended the walk"),
    pytest.param((TURN,), id="the turn is still the newest"),
])
def test_an_escalated_card_is_continued_from_its_newest_turn(checkpoints):
    rig = a_resume_rig(checkpoints)

    payload = resume(rig, an_escalated_run())

    assert ([entry[-1] for entry in rig.driven()], payload["status"], rig.statuses()["run"]) == ([TURN], "done", "done")


def test_an_escalated_card_with_no_turn_saved_is_refused_with_nothing_written():
    rig = a_resume_rig((ENDED,))

    with pytest.raises(NotResumableError, match="no turn left to run"):
        resume(rig, an_escalated_run())

    assert rig.driven() == []


@pytest.mark.parametrize("status", ["done", "merged", "canceled", "archived"])
def test_an_escalated_card_finished_or_dropped_since_is_not_run_again(status):
    rig = a_resume_rig((TURN, ENDED))
    rig.board.board.cards[A1].status = status

    with pytest.raises(NotResumableError) as caught:
        resume(rig, an_escalated_run())

    assert (str(caught.value), rig.journal) == (
        f"run {TASK_RUN_ID} escalated, but card {A1} is {status} since, so there is nothing left to continue", [],
    )


@pytest.mark.parametrize("recorded", ["started", "stopped"])
@pytest.mark.parametrize("status", ["merged", "canceled", "archived"])
def test_a_card_a_person_has_closed_is_not_resumed(recorded, status):
    rig = a_resume_rig()
    rig.board.board.cards[A1].status = status

    with pytest.raises(NotResumableError) as caught:
        resume(rig, a_recorded_task_run([an_in_flight_subtask(recorded)], config=VERIFIABLE))

    assert (str(caught.value), rig.journal) == (
        f"run {TASK_RUN_ID} {recorded}, but card {A1} is {status} since, so there is nothing left to continue", [],
    )


@pytest.mark.parametrize("recorded", ["started", "stopped"])
def test_an_in_flight_card_that_is_done_is_still_resumed_to_finish_its_records(recorded):
    rig = a_resume_rig()
    rig.board.board.cards[A1].status = "done"

    resume(rig, a_recorded_task_run([an_in_flight_subtask(recorded)], config=VERIFIABLE))

    assert len(rig.driven()) == 1


def test_a_started_card_whose_walk_ended_escalated_is_continued_from_its_newest_turn():
    rig = a_resume_rig((TURN, ENDED))

    resume(rig, a_recorded_task_run(config=VERIFIABLE))

    assert [entry[-1] for entry in rig.driven()] == [TURN]


def keeping(commands: list[str], allow_no_verification: bool) -> RunCheckpoint:
    content = {"commands": commands, "allow_no_verification": allow_no_verification}
    return replace(TURN, agent={**TURN.agent, "context_pool": {"items": [{"id": "subtask", "content": content}]}})


def test_an_escalated_card_whose_walk_has_no_suite_is_refused_with_the_relaunch():
    rig = a_resume_rig((keeping([], False), ENDED))

    with pytest.raises(NotResumableError) as caught:
        resume(rig, an_escalated_run(), commands=("uv run pytest",))

    assert (f"`unlit run --card {A1} --branch-prefix {PREFIX} --base-branch main --verify <command>`" in str(caught.value),
            rig.driven(), rig.runs()) == (True, [], [])


def test_an_escalated_card_run_with_the_opt_out_is_continued():
    turn = keeping([], True)
    rig = a_resume_rig((turn, ENDED))

    resume(rig, an_escalated_run())

    assert [entry[-1] for entry in rig.driven()] == [turn]


CHECKED = RunConfig(check=CheckConfig(commands=["c"], max_fixes=3))


def test_a_checked_card_run_resumes_from_a_checkpoint_of_its_cap():
    checkpoint = a_task_checkpoint(digest=checked_task_digest(3))
    rig = a_resume_rig([checkpoint])

    resume(rig, a_recorded_task_run(config=CHECKED))

    assert [entry[8] for entry in rig.driven()] == [checkpoint]


def test_a_checked_card_run_refuses_a_checkpoint_saved_with_no_checker():
    rig = a_resume_rig([a_task_checkpoint()])

    with pytest.raises(CheckpointMismatchError) as caught:
        resume(rig, a_recorded_task_run(config=CHECKED))

    assert (str(caught.value), rig.driven()) == (
        f"workflow changed since checkpoint: checkpoint #3 of card {A1} in run {TASK_RUN_ID!r} was saved under digest"
        f" {TASK_DIGEST}, but workflow 'task' now has digest {checked_task_digest(3)}; {FRESH}",
        [],
    )


@pytest.mark.parametrize("cap, check", [
    pytest.param(3, CheckConfig(commands=["c"], max_fixes=3), id="checked"),
    pytest.param(None, None, id="no-checker"),
])
@pytest.mark.parametrize("unedited, continued", [
    pytest.param(False, True, id="under-its-own-workflow-s-digest"),
    pytest.param(True, False, id="under-the-unedited-digest"),
])
def test_a_task_resume_judges_by_the_runs_own_workflow(cap, check, unedited, continued):
    unedited_digest = TASK_DIGEST if cap is None else checked_task_digest(cap)
    checkpoint = a_task_checkpoint(digest=unedited_digest if unedited else edited_task_digest(cap, EDITS))
    rig = a_resume_rig([checkpoint])
    asked = AskedDigests(rig.workflow_digests)
    rig.workflow_digests = asked
    run = a_recorded_task_run(config=RunConfig(check=check, task_edits=dict(EDITS)))

    if continued:
        resume(rig, run)
    else:
        with pytest.raises(CheckpointMismatchError):
            resume(rig, run)

    assert (asked.calls, [entry[8] for entry in rig.driven()]) == ([(cap, EDITS)], [checkpoint] if continued else [])


def test_recorded_edits_that_no_longer_resolve_refuse_the_resume():
    rig = a_resume_rig()
    rig.workflow_digests = refusing_edits
    queue_a_leftover(rig)
    run = a_recorded_task_run([an_in_flight_subtask(phases=[PLAN])], config=RunConfig(task_edits=dict(EDITS)))

    with pytest.raises(CheckpointMismatchError) as caught:
        resume(rig, run)

    assert str(caught.value) == (
        f"the workflow run {TASK_RUN_ID!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work"
        " with unlit run --card"
    )
    assert (type(caught.value.__cause__), caught.value.__cause__.problems) == (InvalidWorkflowError, PROBLEMS)
    assert (rig.journal, rig.posts(), rig.outbox.rows["k1"].state, rig.driven_from) == (
        [("hold", TASK_RUN_ID, (CLAIM,)), ("release", TOKEN)], [], "pending", [],
    )


@pytest.mark.parametrize("task_edits, digest, relaunch", [
    pytest.param(FAST, edited_task_digest(None, FAST),
                 f"unlit run --card {A1} --branch-prefix {PREFIX} --base-branch main --workflow fast", id="a-named-flow"),
    pytest.param(None, TASK_DIGEST, f"unlit run --card {A1} --branch-prefix {PREFIX} --base-branch main", id="no-flow"),
])
def test_a_canceled_resume_relaunches_its_own_flow(task_edits, digest, relaunch):
    rig = a_resume_rig([a_task_checkpoint(digest=digest)], drive=canceled_mid_walk)

    resume(rig, a_recorded_task_run(config=RunConfig(task_edits=task_edits)))

    assert rig.posts() == [post(compose_canceled(
        run_id=TASK_RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=relaunch,
    ))]


def test_an_escalated_card_of_a_named_flow_with_no_suite_is_refused_with_its_own_flow():
    turn = replace(keeping([], False), digest=edited_task_digest(None, FAST))
    ended = replace(ENDED, digest=edited_task_digest(None, FAST))
    rig = a_resume_rig((turn, ended))
    run = a_recorded_task_run(
        [an_in_flight_subtask("escalated")], status="escalated",
        config=RunConfig(verify=["uv run pytest"], task_edits=FAST),
    )

    with pytest.raises(NotResumableError) as caught:
        resume(rig, run, commands=("uv run pytest",))

    assert (
        f"`unlit run --card {A1} --branch-prefix {PREFIX} --base-branch main --workflow fast --verify <command>`"
        in str(caught.value), rig.driven(),
    ) == (True, [])
