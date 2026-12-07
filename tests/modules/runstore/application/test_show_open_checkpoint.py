"""Use case: show the newest open checkpoint of a card."""
import pytest

from tests.fakes.fake_run_reads import FakeRunReads
from tests.modules.runstore.application.helpers import NOW, controller
from unlit.modules.runstore.contract import CheckpointEntry, CheckpointShown, ReadRefused, SavedEntry, ShowOpenCheckpoint
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import StoreBusyError

BUSY = StoreBusyError("read", 1, 5.0)
WHEN = ShowOpenCheckpoint("c1", "task")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunReads(), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        FakeRunReads({"latest_open_checkpoint": Checkpoint("r1", "c1", 1, "task", "d1", "parked", {}, NOW)}),
        WHEN,
        CheckpointShown(SavedEntry("r1", "c1", 1, CheckpointEntry("task", "d1", "parked", {}, NOW, None))),
        id="shown",
    ),
    pytest.param(
        FakeRunReads(raises={"latest_open_checkpoint": BUSY}), WHEN, ReadRefused("StoreBusyError", str(BUSY)),
        id="refused",
    ),
])
def test_show_open_checkpoint_result(given, when, then):
    assert controller(reads=given).show_open_checkpoint(when) == then
