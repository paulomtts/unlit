"""Use case: list the cards a run saved checkpoints for."""
import pytest

from tests.fakes.edges import NOW
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import CheckpointCardsShown, CheckpointEntry, ListCheckpointCards, ReadRefused

SEED = RecordedRunSeed("r1", checkpoints=(("c1", CheckpointEntry("task", "d1", "parked", {}, NOW, None)),))
WHEN = ListCheckpointCards("r1")


def _runstore(runs, newer):
    runstore = controller(runs=runs)
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param(((SEED,), False), WHEN, CheckpointCardsShown((("c1", "task"),)), id="shown"),
    pytest.param(((), True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused"),
])
def test_list_checkpoint_cards_result(given, when, then):
    assert _runstore(*given).list_checkpoint_cards(when) == then
