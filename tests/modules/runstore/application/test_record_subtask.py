"""Use case: record one subtask of the run this process holds, without its phases."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    HoldRun,
    ReadRecordedRun,
    Recorded,
    RecordRefused,
    RecordSubtask,
    ReleaseRun,
    RunHeld,
    RunRecorded,
    SubtaskEntry,
)

ENTRY = SubtaskEntry("4957ac74", "m13/task-add-gateverdict-and-the-4957ac74", "m13/story-base", "escalated", Path("/w"))
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
STORY = {"card_id": "223f9973", "title": "Gate verdicts", "level": 0}
RECORDED = {
    "card_id": "4957ac74",
    "branch": "m13/task-add-gateverdict-and-the-4957ac74",
    "base_branch": "m13/story-base",
    "status": "escalated",
    "worktree_path": "/w",
}


def _runstore():
    return controller(runs=[RecordedRunSeed("r1", stories=(STORY,))])


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        return step()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _subtasks(runstore):
    recorded = runstore.read_recorded_run(ReadRecordedRun("r1"))
    assert isinstance(recorded, RunRecorded), recorded
    (story,) = [story for story in recorded.run["stories"] if story["card_id"] == "223f9973"]
    return [{key: subtask[key] for key in RECORDED} for subtask in story["subtasks"]]


def _record(runstore, held, when):
    if not held:
        return runstore.record_subtask(when)
    return _held(runstore, lambda: runstore.record_subtask(when))


@pytest.mark.parametrize("given, when, then, written", [
    pytest.param(True, RecordSubtask("223f9973", ENTRY), Recorded(), [RECORDED], id="recorded"),
    pytest.param(
        False, RecordSubtask("223f9973", ENTRY), RecordRefused("NoRunOpenError", NO_RUN), [], id="refused no run",
    ),
])
def test_record_subtask_result(given, when, then, written):
    runstore = _runstore()
    assert (_record(runstore, given, when), _subtasks(runstore)) == (then, written)


def test_a_value_error_from_the_journal_propagates():
    runstore = _runstore()
    with pytest.raises(ValueError, match="status"):
        _held(runstore, lambda: runstore.record_subtask(RecordSubtask("223f9973", replace(ENTRY, status="bogus"))))
