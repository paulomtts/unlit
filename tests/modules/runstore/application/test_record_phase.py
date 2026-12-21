"""Use case: record one phase of a subtask of the run this process holds."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    HoldRun,
    PhaseEntry,
    ReadRecordedRun,
    Recorded,
    RecordPhase,
    RecordRefused,
    ReleaseRun,
    RunHeld,
    RunRecorded,
)

AT = datetime(2026, 9, 30, tzinfo=UTC)
ENTRY = PhaseEntry("verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "ValueError: gate blew up")
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
STORY = {"card_id": "223f9973", "title": "Gate verdicts", "level": 0}
SUBTASK = {"card_id": "4957ac74", "branch": "m13/task-add-gateverdict-and-the-4957ac74", "base_branch": "m13/story-base"}
RECORDED = {"name": "verify", "status": "failed", "detail": "ValueError: gate blew up"}


def _runstore():
    return controller(runs=[RecordedRunSeed("r1", stories=(STORY,), subtasks=(("223f9973", SUBTASK),))])


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        return step()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _phases(runstore):
    recorded = runstore.read_recorded_run(ReadRecordedRun("r1"))
    assert isinstance(recorded, RunRecorded), recorded
    (story,) = [story for story in recorded.run["stories"] if story["card_id"] == "223f9973"]
    (subtask,) = [subtask for subtask in story["subtasks"] if subtask["card_id"] == "4957ac74"]
    return [{key: phase[key] for key in RECORDED} for phase in subtask["phases"]]


def _record(runstore, held, when):
    if not held:
        return runstore.record_phase(when)
    return _held(runstore, lambda: runstore.record_phase(when))


@pytest.mark.parametrize("given, when, then, written", [
    pytest.param(True, RecordPhase("223f9973", "4957ac74", ENTRY), Recorded(), [RECORDED], id="recorded"),
    pytest.param(
        False, RecordPhase("223f9973", "4957ac74", ENTRY), RecordRefused("NoRunOpenError", NO_RUN), [],
        id="refused no run",
    ),
])
def test_record_phase_result(given, when, then, written):
    runstore = _runstore()
    assert (_record(runstore, given, when), _phases(runstore)) == (then, written)


def test_a_value_error_from_the_journal_propagates():
    runstore = _runstore()
    with pytest.raises(ValueError, match="status"):
        _held(runstore, lambda: runstore.record_phase(RecordPhase("223f9973", "4957ac74", replace(ENTRY, status="bogus"))))
