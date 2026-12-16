"""Use case: show the held run's latest checkpoint of a card."""
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    CheckpointShown,
    HoldRun,
    RecordRefused,
    ReleaseRun,
    RunHeld,
    SavedEntry,
    ShowCheckpoint,
)

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
WHEN = ShowCheckpoint("c1", turn_only=True)
TURN = CheckpointEntry("task", "d1", "turn", {}, AT, None)
PARKED = CheckpointEntry("task", "d1", "parked", {}, AT, None)


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        return step()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _show(checkpoints, held, when):
    runstore = controller(runs=[RecordedRunSeed("r1", checkpoints=checkpoints)])
    if not held:
        return runstore.show_checkpoint(when)
    return _held(runstore, lambda: runstore.show_checkpoint(when))


@pytest.mark.parametrize("given, when, then", [
    pytest.param(((), True), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        ((("c1", TURN),), True), WHEN, CheckpointShown(SavedEntry("r1", "c1", 0, TURN)), id="shown",
    ),
    pytest.param(((), False), WHEN, RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
])
def test_show_checkpoint_result(given, when, then):
    assert _show(*given, when) == then


def test_the_checkpoint_asked_for_is_the_cards_and_the_turn_only_flag() -> None:
    runstore = controller(runs=[RecordedRunSeed("r1", checkpoints=(("c1", TURN), ("c1", PARKED), ("c2", TURN)))])
    shown = _held(runstore, lambda: (
        runstore.show_checkpoint(ShowCheckpoint("c1", turn_only=True)),
        runstore.show_checkpoint(ShowCheckpoint("c1")),
    ))
    assert shown == (
        CheckpointShown(SavedEntry("r1", "c1", 0, TURN)),
        CheckpointShown(SavedEntry("r1", "c1", 1, PARKED)),
    )
