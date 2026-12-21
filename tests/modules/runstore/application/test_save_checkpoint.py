"""Use case: save one checkpoint of a subtask of the run this process holds."""
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    CheckpointShown,
    FloorEntry,
    HoldRun,
    Recorded,
    RecordRefused,
    ReleaseRun,
    RunHeld,
    SaveCheckpoint,
    SavedEntry,
    ShowRunCheckpoint,
)

CARD_ID = "921ed349"
AT = datetime(2026, 9, 26, tzinfo=UTC)
ENTRY = CheckpointEntry(
    "floors", "d1", "turn", {"name": "subtask-921ed349"}, AT, FloorEntry("explore", 0, "run-2026-09-26-02", 2)
)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
SHOWN = ShowRunCheckpoint("r1", CARD_ID)


def _runstore():
    return controller(runs=[RecordedRunSeed("r1")])


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        return step()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _record(runstore, held, when):
    if not held:
        return runstore.save_checkpoint(when)
    return _held(runstore, lambda: runstore.save_checkpoint(when))


@pytest.mark.parametrize("given, when, then, written", [
    pytest.param(
        True, SaveCheckpoint(CARD_ID, ENTRY), Recorded(), CheckpointShown(SavedEntry("r1", CARD_ID, 0, ENTRY)),
        id="recorded",
    ),
    pytest.param(
        False, SaveCheckpoint(CARD_ID, ENTRY), RecordRefused("NoRunOpenError", NO_RUN), CheckpointShown(None),
        id="refused no run",
    ),
])
def test_save_checkpoint_result(given, when, then, written):
    runstore = _runstore()
    assert (_record(runstore, given, when), runstore.show_run_checkpoint(SHOWN)) == (then, written)


def test_a_type_error_from_the_journal_propagates():
    runstore = _runstore()
    unserializable = replace(ENTRY, agent={"x": {1}})
    with pytest.raises(TypeError, match="not JSON serializable"):
        _held(runstore, lambda: runstore.save_checkpoint(SaveCheckpoint(CARD_ID, unserializable)))
    assert runstore.show_run_checkpoint(SHOWN) == CheckpointShown(None)
