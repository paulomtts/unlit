from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.fakes.fake_clock import FakeClock
from tests.modules.runs.application.wired import RunSeed, Wired, wired
from tests.modules.runs.builders import a_checkpoint, a_milestone_run
from unlit.modules.runs.application.services.reset_service import ResetService
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.errors import (
    NotResettableError,
    RecordsRefusedError,
    ResetOfLiveRunError,
    UnknownRunError,
)
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import RunCheckpoint

RUN = "r1"

NOWHERE = SANDBOX / "nowhere"

LIVE = LeaseHolder(run_id=RUN, pid=41, host=HERE, heartbeat_at=NOW - timedelta(seconds=5))

ELSEWHERE = LeaseHolder(run_id=RUN, pid=0, host="other.invalid", heartbeat_at=NOW - timedelta(seconds=5))

DEAD = LeaseHolder(run_id=RUN, pid=7, host="old", heartbeat_at=NOW - timedelta(minutes=10))

CARD = a_checkpoint("card-1", 1, "turn", run_id=RUN)

OTHER_OPEN = a_checkpoint("card-1", 2, "turn", run_id="r0")

REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"

UNKNOWN_TEXT = f"run 'r1' is not in the projection for {REPO} (`unlit runs` lists the ones that are)"

LIVE_TEXT = (
    f"run r1 is still running in pid 41 on {HERE} (heartbeat 5s ago); `unlit cancel r1` stops it, and `unlit reset` is"
    " for a run nobody is driving"
)

ELSEWHERE_TEXT = (
    "run r1 is still running in pid 0 on other.invalid (heartbeat 5s ago); `unlit cancel r1` stops it, and"
    " `unlit reset` is for a run nobody is driving"
)

DONE_TEXT = "run r1 finished (done), so there is nothing to close; start new work with `unlit run`"

CANCELED_MESSAGE = (
    "run r1 is canceled; `unlit resume r1` refuses it, and a relaunch starts its cards from their first phase"
)

ALREADY_MESSAGE = "run r1 was already canceled; nothing was written"


def a_run(status: str = "stopped", workflow: str = "task") -> Run:
    return a_milestone_run(RUN, status=status, workflow=workflow).model_copy(update={"repo_dir": REPO})


def canceled(run: Run) -> Run:
    return run.model_copy(update={"status": "canceled"})


def a_store(
    run: Run | None = None, checkpoints: Sequence[RunCheckpoint] = (), lease: LeaseHolder | None = None,
) -> Wired:
    """The program over `REPO` with `run` recorded, `checkpoints` committed after it, and `lease`, when given, written
    as the run's lease row."""
    w = wired(recorded=[RunSeed(run)] if run is not None else [], checkpoints=checkpoints, alive={41: True, 7: False})
    if lease is not None:
        a_lease_row(w, lease)
    return w


def a_lease_row(w: Wired, holder: LeaseHolder) -> None:
    """The `run_leases` row of `holder`'s run in `REPO`'s project, open and beating at `holder.heartbeat_at`."""
    w.app.ports.runs.records.locate(REPO)
    with w.app.run_store.connect() as connection:
        project = connection.execute("SELECT id FROM projects WHERE repo_dir = ?", (str(REPO),)).fetchone()["id"]
        connection.execute(
            "INSERT OR REPLACE INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at,"
            " accepting) VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (
                project, holder.run_id, "their-token", holder.pid, holder.host, holder.heartbeat_at.isoformat(),
                holder.heartbeat_at.isoformat(),
            ),
        )
        connection.commit()


def kinds(w: Wired) -> list[str]:
    """The kinds of the events the store holds for `RUN`, oldest first; none while the store has no `events` table."""
    with w.app.run_store.connect() as connection:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE name = 'events'").fetchone() is None:
            return []
        rows = connection.execute("SELECT kind FROM events WHERE run_id = ? ORDER BY seq", (RUN,)).fetchall()
    return [row["kind"] for row in rows]


def reset(w: Wired, clock: FakeClock | None = None, folder: Path = REPO) -> dict[str, object]:
    return ResetService(w.app.ports.runs.records, clock or FakeClock(NOW)).reset(RUN, folder)


def held_after(w: Wired) -> LeaseHolder | None:
    return w.app.ports.runs.records.live_lease(RUN)


def test_a_reset_holds_the_run_records_it_canceled_releases_then_reads_its_cards():
    run = a_run()
    w = a_store(run, [CARD])
    before = kinds(w)
    clock = FakeClock(NOW)

    payload = reset(w, clock)

    assert (kinds(w)[len(before):], w.run(RUN), held_after(w), clock.reads, payload) == (
        ["lease_acquired", "run_upsert"],
        canceled(run),
        None,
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
    w = a_store(run)
    before = kinds(w)

    payload = reset(w)

    assert (payload["previous_status"], payload["already_canceled"], kinds(w)[len(before):], w.run(RUN)) == (
        status, False, ["lease_acquired", "run_upsert"], canceled(run),
    )


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("cancelled", id="cancelled"),
])
def test_an_already_canceled_run_is_held_and_released_with_nothing_written(status):
    w = a_store(a_run(status), [CARD])
    before = (kinds(w), w.run(RUN))

    payload = reset(w)

    assert ((kinds(w)[len(before[0]):], w.run(RUN)), held_after(w), payload) == (
        (["lease_acquired"], before[1]),
        None,
        {"run_id": RUN, "previous_status": "canceled", "status": "canceled", "already_canceled": True,
         "cards": [{"card_id": "card-1", "workflow": "task", "open_in": None}], "message": ALREADY_MESSAGE},
    )


@pytest.mark.parametrize("given, folder, error, message", [
    pytest.param({}, REPO, UnknownRunError, UNKNOWN_TEXT, id="unknown-run"),
    pytest.param({"run": a_run(), "lease": LIVE}, REPO, ResetOfLiveRunError, LIVE_TEXT, id="live-this-host"),
    pytest.param({"run": a_run(), "lease": ELSEWHERE}, REPO, ResetOfLiveRunError, ELSEWHERE_TEXT,
                 id="live-another-host"),
    pytest.param({"run": a_run("done"), "lease": LIVE}, REPO, ResetOfLiveRunError, LIVE_TEXT, id="live-and-done"),
    pytest.param({"run": a_run("done")}, REPO, NotResettableError, DONE_TEXT, id="done-task"),
    pytest.param({"run": a_run("done", "milestone")}, REPO, NotResettableError, DONE_TEXT, id="done-milestone"),
    pytest.param({"run": a_run()}, NOWHERE, RecordsRefusedError, f"RepoDirError: {REPO_DIR}", id="repo-dir"),
    pytest.param({}, NOWHERE, RecordsRefusedError, f"RepoDirError: {REPO_DIR}", id="repo-dir-before-the-run-is-read"),
    pytest.param({"run": a_run(), "lease": LIVE}, NOWHERE, RecordsRefusedError, f"RepoDirError: {REPO_DIR}",
                 id="repo-dir-before-the-lease-is-read"),
])
def test_a_refused_reset_holds_and_writes_nothing(given, folder, error, message):
    w = a_store(**given)
    before = (kinds(w), w.run(RUN), held_after(w))

    with pytest.raises(error) as caught:
        reset(w, folder=folder)

    assert (str(caught.value), (kinds(w), w.run(RUN), held_after(w))) == (message, before)


@pytest.mark.parametrize("status, written", [
    pytest.param("stopped", ["run_upsert"], id="stopped"),
    pytest.param("canceled", [], id="already-canceled"),
])
def test_a_displaced_dead_holder_is_reported_under_took_over(status, written):
    w = a_store(a_run(status), lease=DEAD)
    before = kinds(w)

    payload = reset(w)

    assert (payload["took_over"], kinds(w)[len(before):], w.run(RUN).status, held_after(w)) == (
        {"pid": 7, "host": "old", "heartbeat_at": DEAD.heartbeat_at.isoformat()},
        ["lease_taken_over", *written],
        "canceled",
        None,
    )


@pytest.mark.parametrize("checkpoints, cards", [
    pytest.param([CARD], [("card-1", "task", None)], id="none-open"),
    pytest.param([CARD, OTHER_OPEN], [("card-1", "task", "r0")], id="another-run"),
    pytest.param([a_checkpoint("card-1", 1, "done", run_id=RUN)], [("card-1", "task", None)],
                 id="done-card-included"),
    pytest.param(
        [a_checkpoint("card-2", 1, "turn", run_id=RUN), a_checkpoint("card-1", 2, "turn", run_id=RUN),
         a_checkpoint("card-1", 3, "turn", workflow="integrate", run_id=RUN)],
        [("card-1", "integrate", None), ("card-1", "task", None), ("card-2", "task", None)], id="ordered",
    ),
    pytest.param([CARD, a_checkpoint("card-1", 2, "turn", workflow="integrate", run_id="r0")],
                 [("card-1", "task", None)], id="only-its-own-pairs"),
])
def test_each_checkpointed_pair_is_reported_with_the_run_a_relaunch_would_continue(checkpoints, cards):
    w = a_store(a_run(), checkpoints)

    payload = reset(w)

    assert payload["cards"] == [{"card_id": card, "workflow": workflow, "open_in": open_in} for card, workflow, open_in in cards]
