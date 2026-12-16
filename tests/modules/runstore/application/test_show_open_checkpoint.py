"""Use case: show the newest open checkpoint of a card."""
import pytest

from tests.fakes.edges import NOW
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import CheckpointEntry, CheckpointShown, ReadRefused, SavedEntry, ShowOpenCheckpoint

PARKED = CheckpointEntry("task", "d1", "parked", {}, NOW, None)
WHEN = ShowOpenCheckpoint("c1", "task")


def _runstore(runs, newer):
    runstore = controller(runs=runs)
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param(((), False), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        ((RecordedRunSeed("r1", checkpoints=(("c1", PARKED),)),), False), WHEN, CheckpointShown(SavedEntry("r1", "c1", 0, PARKED)),
        id="shown",
    ),
    pytest.param(((), True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused"),
])
def test_show_open_checkpoint_result(given, when, then):
    assert _runstore(*given).show_open_checkpoint(when) == then
