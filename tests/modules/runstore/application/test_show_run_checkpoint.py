"""Use case: show a named run's latest checkpoint of a card, with no hold."""
import pytest

from tests.fakes.edges import NOW
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import CheckpointEntry, CheckpointShown, ReadRefused, SavedEntry, ShowRunCheckpoint

WHEN = ShowRunCheckpoint("r1", "c1", turn_only=True)
TURN = CheckpointEntry("task", "d1", "turn", {}, NOW, None)
PARKED = CheckpointEntry("task", "d1", "parked", {}, NOW, None)
OTHER = CheckpointEntry("task", "d2", "turn", {}, NOW, None)
ENTRIES = {"turn": TURN, "parked": PARKED}


def _runstore(runs, newer):
    runstore = controller(runs=runs)
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param(((RecordedRunSeed("r1"),), False), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        ((RecordedRunSeed("r1", checkpoints=(("c1", TURN),)),), False),
        WHEN,
        CheckpointShown(SavedEntry("r1", "c1", 0, TURN)),
        id="shown",
    ),
    pytest.param(((), True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused"),
])
def test_show_run_checkpoint_result(given, when, then):
    assert _runstore(*given).show_run_checkpoint(when) == then


@pytest.mark.parametrize("when, asked", [
    pytest.param(ShowRunCheckpoint("r1", "c1"), ("r1", "c1", 1, "parked"), id="any-reason"),
    pytest.param(ShowRunCheckpoint("r2", "c9", turn_only=True), ("r2", "c9", 0, "turn"), id="turn-only"),
])
def test_the_checkpoint_asked_for_is_the_runs_the_cards_and_the_turn_only_flag(when, asked) -> None:
    runstore = controller(runs=[
        RecordedRunSeed("r1", checkpoints=(("c1", TURN), ("c1", PARKED), *[("c9", OTHER)] * 3)),
        RecordedRunSeed("r2", checkpoints=(("c9", TURN), ("c9", PARKED), *[("c1", OTHER)] * 3)),
    ])
    run_id, card_id, seq, reason = asked
    assert runstore.show_run_checkpoint(when) == CheckpointShown(SavedEntry(run_id, card_id, seq, ENTRIES[reason]))
