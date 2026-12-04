from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_run_records import FakeRunRecords
from tests.modules.runs.builders import a_checkpoint, a_milestone_run
from unlit.modules.runs.application.services.reset_service import ResetService
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.errors import (
    LeaseHeldError,
    NotResettableError,
    RecordsRefusedError,
    ResetOfLiveRunError,
    RunIsLiveError,
    UnknownRunError,
)
from unlit.modules.runs.domain.models import Run

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

RUN = "r1"

FOLDER = Path("rel/repo")

TOKEN = "lease-token"

LIVE = LeaseHolder(run_id=RUN, pid=41, host="h", heartbeat_at=NOW - timedelta(seconds=5))

ELSEWHERE = LeaseHolder(run_id=RUN, pid=0, host="other.invalid", heartbeat_at=NOW - timedelta(seconds=5))

DEAD = LeaseHolder(run_id=RUN, pid=7, host="old", heartbeat_at=NOW - timedelta(minutes=10))

CARD = a_checkpoint("card-1", 1, "turn", run_id=RUN)

OTHER_OPEN = a_checkpoint("card-1", 2, "turn", run_id="r0")

BUSY = RecordsRefusedError("StoreBusyError", "the store stayed busy")

REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"

UNKNOWN_TEXT = "run 'r1' is not in the projection for /repo (`unlit runs` lists the ones that are)"

LIVE_TEXT = (
    "run r1 is still running in pid 41 on h (heartbeat 5s ago); `unlit cancel r1` stops it, and `unlit reset` is for a"
    " run nobody is driving"
)

ELSEWHERE_TEXT = (
    "run r1 is still running in pid 0 on other.invalid (heartbeat 5s ago); `unlit cancel r1` stops it, and"
    " `unlit reset` is for a run nobody is driving"
)

STATUS_TEXT = "run r1 is still running in pid 41 on h (heartbeat 5s ago); wait for it to exit, or `unlit status r1`"

DONE_TEXT = "run r1 finished (done), so there is nothing to close; start new work with `unlit run`"

CANCELED_MESSAGE = (
    "run r1 is canceled; `unlit resume r1` refuses it, and a relaunch starts its cards from their first phase"
)

ALREADY_MESSAGE = "run r1 was already canceled; nothing was written"


def a_run(status: str = "stopped", workflow: str = "task") -> Run:
    return a_milestone_run(RUN, status=status, workflow=workflow)


def canceled(run: Run) -> Run:
    return run.model_copy(update={"status": "canceled"})


def reset(records: FakeRunRecords, clock: FakeClock | None = None) -> dict[str, object]:
    return ResetService(records, clock or FakeClock(NOW)).reset(RUN, FOLDER)


def test_a_reset_holds_the_run_records_it_canceled_releases_then_reads_its_cards():
    run = a_run()
    records = FakeRunRecords(runs={RUN: run}, checkpoints=[CARD])
    clock = FakeClock(NOW)

    payload = reset(records, clock)

    assert (records.journal, clock.reads, payload) == (
        [("hold", RUN, ()), ("record_run", canceled(run)), ("release", TOKEN), ("checkpoint_cards", RUN)],
        0,
        {"run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False,
         "cards": [{"card_id": "card-1", "workflow": "task", "open_in": None}], "message": CANCELED_MESSAGE},
    )


@pytest.mark.parametrize("status, workflow", [
    pytest.param("stopped", "task", id="stopped-task"),
    pytest.param("escalated", "task", id="escalated-task"),
    pytest.param("started", "task", id="started-task"),
    pytest.param("stopped", "milestone", id="stopped-milestone"),
    pytest.param("escalated", "milestone", id="escalated-milestone"),
    pytest.param("started", "milestone", id="started-milestone"),
])
def test_every_resettable_status_of_either_workflow_is_closed(status, workflow):
    run = a_run(status, workflow)
    records = FakeRunRecords(runs={RUN: run})

    payload = reset(records)

    assert (payload["previous_status"], payload["already_canceled"], records.journal) == (
        status, False, [("hold", RUN, ()), ("record_run", canceled(run)), ("release", TOKEN), ("checkpoint_cards", RUN)],
    )


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("cancelled", id="cancelled"),
])
def test_an_already_canceled_run_is_held_and_released_with_nothing_written(status):
    records = FakeRunRecords(runs={RUN: a_run(status)}, checkpoints=[CARD])

    payload = reset(records)

    assert (records.journal, payload) == (
        [("hold", RUN, ()), ("release", TOKEN), ("checkpoint_cards", RUN)],
        {"run_id": RUN, "previous_status": "canceled", "status": "canceled", "already_canceled": True,
         "cards": [{"card_id": "card-1", "workflow": "task", "open_in": None}], "message": ALREADY_MESSAGE},
    )


@pytest.mark.parametrize("given, error, message", [
    pytest.param({}, UnknownRunError, UNKNOWN_TEXT, id="unknown-run"),
    pytest.param({"runs": {RUN: a_run()}, "leases": [LIVE]}, ResetOfLiveRunError, LIVE_TEXT, id="live-this-host"),
    pytest.param({"runs": {RUN: a_run()}, "leases": [ELSEWHERE]}, ResetOfLiveRunError, ELSEWHERE_TEXT,
                 id="live-another-host"),
    pytest.param({"runs": {RUN: a_run("done")}, "leases": [LIVE]}, ResetOfLiveRunError, LIVE_TEXT, id="live-and-done"),
    pytest.param({"runs": {RUN: a_run("done")}}, NotResettableError, DONE_TEXT, id="done-task"),
    pytest.param({"runs": {RUN: a_run("done", "milestone")}}, NotResettableError, DONE_TEXT, id="done-milestone"),
    pytest.param({"runs": {RUN: a_run()}, "located": RecordsRefusedError("RepoDirError", REPO_DIR)}, RecordsRefusedError,
                 f"RepoDirError: {REPO_DIR}", id="repo-dir"),
    pytest.param({"located": RecordsRefusedError("RepoDirError", REPO_DIR)}, RecordsRefusedError,
                 f"RepoDirError: {REPO_DIR}", id="repo-dir-before-the-run-is-read"),
    pytest.param({"runs": {RUN: a_run()}, "leases": [LIVE], "located": RecordsRefusedError("RepoDirError", REPO_DIR)},
                 RecordsRefusedError, f"RepoDirError: {REPO_DIR}", id="repo-dir-before-the-lease-is-read"),
])
def test_a_refused_reset_holds_and_writes_nothing(given, error, message):
    records = FakeRunRecords(**given)

    with pytest.raises(error) as caught:
        reset(records)

    assert (str(caught.value), records.journal) == (message, [])


def test_a_live_holder_that_slips_past_the_check_is_refused_on_entry():
    records = FakeRunRecords(runs={RUN: a_run()}, refusal=LIVE)

    with pytest.raises(RunIsLiveError) as caught:
        reset(records)

    assert (str(caught.value), type(caught.value.__cause__), records.journal) == (
        STATUS_TEXT, LeaseHeldError, [("hold", RUN, ())],
    )


def test_a_store_refusal_on_entry_propagates_with_nothing_written():
    records = FakeRunRecords(runs={RUN: a_run()}, hold_refusal=BUSY)

    with pytest.raises(RecordsRefusedError) as caught:
        reset(records)

    assert (caught.value is BUSY, records.journal) == (True, [("hold", RUN, ())])


def test_the_status_is_reread_under_the_hold_and_a_done_run_is_never_overwritten():
    records = FakeRunRecords(runs={RUN: a_run()}, held_runs={RUN: a_run("done")})

    with pytest.raises(NotResettableError) as caught:
        reset(records)

    assert (str(caught.value), records.journal) == (DONE_TEXT, [("hold", RUN, ()), ("release", TOKEN)])


def test_a_run_missing_under_the_hold_is_closed_from_the_first_read():
    run = a_run()
    records = FakeRunRecords(runs={RUN: run}, held_runs={RUN: None})

    payload = reset(records)

    assert (payload["previous_status"], payload["already_canceled"], records.journal) == (
        "stopped", False,
        [("hold", RUN, ()), ("record_run", canceled(run)), ("release", TOKEN), ("checkpoint_cards", RUN)],
    )


@pytest.mark.parametrize("status, written", [
    pytest.param("stopped", [("record_run", canceled(a_run()))], id="stopped"),
    pytest.param("canceled", [], id="already-canceled"),
])
def test_a_displaced_dead_holder_is_reported_under_took_over(status, written):
    records = FakeRunRecords(runs={RUN: a_run(status)}, took_over=DEAD)

    payload = reset(records)

    assert (payload["took_over"], records.journal) == (
        {"pid": 7, "host": "old", "heartbeat_at": "2026-10-07T11:50:00+00:00"},
        [("hold", RUN, ()), *written, ("release", TOKEN), ("checkpoint_cards", RUN)],
    )


@pytest.mark.parametrize("checkpoints, open_checkpoints, cards", [
    pytest.param([CARD], {}, [("card-1", "task", None)], id="none-open"),
    pytest.param([CARD], {("card-1", "task"): CARD}, [("card-1", "task", None)], id="own-row"),
    pytest.param([CARD], {("card-1", "task"): OTHER_OPEN}, [("card-1", "task", "r0")], id="another-run"),
    pytest.param([a_checkpoint("card-1", 1, "done", run_id=RUN)], {}, [("card-1", "task", None)],
                 id="done-card-included"),
    pytest.param(
        [a_checkpoint("card-2", 1, "turn", run_id=RUN), a_checkpoint("card-1", 2, "turn", run_id=RUN),
         a_checkpoint("card-1", 3, "turn", workflow="integrate", run_id=RUN)],
        {}, [("card-1", "integrate", None), ("card-1", "task", None), ("card-2", "task", None)], id="ordered",
    ),
    pytest.param([CARD, a_checkpoint("card-1", 2, "turn", workflow="integrate", run_id="r0")], {},
                 [("card-1", "task", None)], id="only-its-own-pairs"),
])
def test_each_checkpointed_pair_is_reported_with_the_run_a_relaunch_would_continue(checkpoints, open_checkpoints, cards):
    records = FakeRunRecords(runs={RUN: a_run()}, checkpoints=checkpoints, open_checkpoints=open_checkpoints)

    payload = reset(records)

    assert payload["cards"] == [{"card_id": card, "workflow": workflow, "open_in": open_in} for card, workflow, open_in in cards]


def test_a_refusal_reading_the_cards_propagates_after_the_status_is_recorded():
    run = a_run()
    records = FakeRunRecords(runs={RUN: run}, checkpoints=[CARD], open_checkpoints={("card-1", "task"): BUSY})

    with pytest.raises(RecordsRefusedError) as caught:
        reset(records)

    assert (caught.value is BUSY, records.journal) == (
        True, [("hold", RUN, ()), ("record_run", canceled(run)), ("release", TOKEN), ("checkpoint_cards", RUN)],
    )
