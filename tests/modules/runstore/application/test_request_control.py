"""Use case: record a pause or a cancel for the process that holds a run."""
import os
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store, wired
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.contract import (
    Applied,
    ApplyControls,
    ControlRecord,
    ControlRecorded,
    ControlRequestRefused,
    HandOffRun,
    HoldRun,
    Recorded,
    RecordRun,
    ReleaseRun,
    RequestControl,
    RunHeld,
    SetLeaseHolder,
    ShowEvents,
)
from unlit.modules.runstore.domain.errors import DeadRunError, NotAcceptingError, NotRunningError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow

RUN = "run-c"
MISSING = SANDBOX / "missing"
LATER = NOW + timedelta(seconds=5)
STALE = NOW + timedelta(seconds=31)
RUN_EVENTS = ShowEvents(RUN, False, None, None, None, None, None)


def running(
    run_id: str = RUN,
    *,
    host: str = "elsewhere",
    pid: int = 41,
    now: datetime = NOW,
    alive: dict[int, bool] | None = None,
    accepting: bool = True,
    status: str = "started",
) -> str:
    """Leave the run `run_id` of `REPO` recorded with `status` and leased, at `now`, to `pid` on `host` by another
    program, its control window closed unless `accepting`; answer the lease's token."""
    runstore = wired(host=host, now=now, alive=alive).runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id))
    assert isinstance(hold, RunHeld), hold
    recorded = runstore.record_run(RecordRun(RecordedRunSeed(run_id, status=status).run_row()))
    assert isinstance(recorded, Recorded), recorded
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    if not accepting:
        runstore.apply_controls(ApplyControls(hold.token, lambda: None, StopSignal()))
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()
    return hold.token


TOKEN = "the token of the lease the given left"
"""Stands for the token `running` answered, wherever a recorded row is addressed to that one."""

LEASE = LeaseRow(RUN, TOKEN, 41, "elsewhere", NOW, NOW, True)
"""The lease `running()` leaves, as the store reads it back, its token aside."""


def _cancelled() -> str:
    token = running()
    first = controller().request_control(RequestControl(RUN, "cancel", REPO))
    assert first == ControlRecorded(ControlRecord(ControlRow(RUN, 0, token, "cancel", NOW, None), False, "cancel")), first
    return token


def _nothing() -> None:
    return None


def _placed(answer: object, token: str | None) -> object:
    """`answer` with its row's lease replaced by `TOKEN` when it is `token`; any other answer as it is."""
    if isinstance(answer, ControlRecorded) and answer.record.row.lease == token:
        return ControlRecorded(replace(answer.record, row=replace(answer.record.row, lease=TOKEN)))
    return answer


@pytest.mark.parametrize("given, program, when, then", [
    pytest.param(
        running, {}, RequestControl(RUN, "pause", REPO),
        ControlRecorded(ControlRecord(ControlRow(RUN, 0, TOKEN, "pause", NOW, None), False, "pause")), id="recorded",
    ),
    pytest.param(
        _cancelled, {}, RequestControl(RUN, "pause", REPO),
        ControlRecorded(ControlRecord(ControlRow(RUN, 0, TOKEN, "cancel", NOW, None), True, "cancel")),
        id="already-recorded",
    ),
    pytest.param(
        _nothing, {}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("UnknownRunError", str(UnknownRunError(RUN, None, control=True))), id="unknown-run",
    ),
    pytest.param(
        lambda: running(status="stopped"), {}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("NotRunningError", str(NotRunningError(RUN, "stopped", "pause"))), id="not-running",
    ),
    pytest.param(
        running, {"now": STALE}, RequestControl(RUN, "cancel", REPO),
        ControlRequestRefused("DeadRunError", str(DeadRunError(RUN, LEASE, STALE))), id="dead-run",
    ),
    pytest.param(
        lambda: running(accepting=False), {}, RequestControl(RUN, "cancel", REPO),
        ControlRequestRefused("NotAcceptingError", str(NotAcceptingError(RUN))), id="not-accepting",
    ),
    pytest.param(
        newer_store, {}, RequestControl(RUN, "pause", REPO), ControlRequestRefused("StoreSchemaError", NEWER_REFUSAL),
        id="store-schema",
    ),
    pytest.param(
        _nothing, {}, RequestControl(RUN, "pause", MISSING),
        ControlRequestRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING})"),
        id="repo-dir-missing",
    ),
    pytest.param(
        running, {}, RequestControl(RUN, "resume", REPO),
        ControlRequestRefused("ValueError", "unknown control command 'resume'; expected one of pause, cancel"),
        id="unknown-command",
    ),
])
def test_request_control(given, program, when, then):
    """`given` writes the store and answers the lease's token, if any, which a recorded row shows as `TOKEN`;
    `program` wires the requesting program."""
    token = given()
    assert _placed(controller(**program).request_control(when), token) == then


def test_one_now_judges_liveness_and_stamps_the_request():
    token = running()
    w = wired()
    reads = w.fakes.clock.reads

    paused = w.runstore.request_control(RequestControl(RUN, "pause", REPO))
    w.fakes.clock.advance(5)
    cancelled = w.runstore.request_control(RequestControl(RUN, "cancel", REPO))

    assert (paused, cancelled, w.fakes.clock.reads - reads) == (
        ControlRecorded(ControlRecord(ControlRow(RUN, 0, token, "pause", NOW, None), False, "pause")),
        ControlRecorded(ControlRecord(ControlRow(RUN, 1, token, "cancel", LATER, None), False, "cancel")),
        2,
    )


@pytest.mark.parametrize("when, kind", [
    pytest.param(RequestControl(RUN, "resume", MISSING), "ValueError", id="unknown-command"),
    pytest.param(RequestControl(RUN, "pause", MISSING), "RepoDirError", id="repo-dir-missing"),
])
def test_nothing_is_asked_before_the_command_and_the_folder_are_checked(when, kind):
    running()
    w = wired()
    before = w.runstore.events(RUN_EVENTS)
    reads = w.fakes.clock.reads

    answer = w.runstore.request_control(when)
    asked = w.fakes.clock.reads - reads

    assert (type(answer), answer.kind, asked, w.runstore.events(RUN_EVENTS)) == (ControlRequestRefused, kind, 0, before)


HERE_41 = {"host": HERE, "pid": 41, "alive": {41: True, os.getpid(): True}}


@pytest.mark.parametrize("given, program, verdict", [
    pytest.param(HERE_41, {"now": LATER, "alive": {41: True}}, True, id="fresh-here-alive"),
    pytest.param(HERE_41, {"now": LATER, "alive": {41: False}}, False, id="fresh-here-dead-pid"),
    pytest.param({"host": "other-host", "pid": 99}, {"now": LATER, "alive": {}}, True, id="fresh-other-host-dead-pid"),
    pytest.param(HERE_41, {"now": NOW + timedelta(seconds=30), "alive": {41: True}}, True, id="heartbeat-on-the-boundary"),
    pytest.param(HERE_41, {"now": STALE, "alive": {41: True}}, False, id="stale-31s"),
])
def test_liveness_is_judged_on_this_host(given, program, verdict):
    """`verdict` `True`: the request is recorded; `False`: it is refused as a dead run."""
    running(**given)

    answer = controller(**program).request_control(RequestControl(RUN, "pause", REPO))

    judged = (ControlRecorded, None) if verdict else (ControlRequestRefused, "DeadRunError")
    assert (type(answer), getattr(answer, "kind", None)) == judged, answer


def test_the_store_is_asked_as_the_located_repository_not_as_the_path_typed(monkeypatch):
    monkeypatch.setenv("HOME", str(SANDBOX))
    token = running()

    answer = controller().request_control(RequestControl(RUN, "pause", Path("~/repo")))

    assert answer == ControlRecorded(ControlRecord(ControlRow(RUN, 0, token, "pause", NOW, None), False, "pause"))
