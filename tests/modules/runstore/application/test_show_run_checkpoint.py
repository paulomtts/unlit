"""Use case: show a named run's latest checkpoint of a card, with no hold."""
import pytest

from tests.fakes.fake_run_reads import FakeRunReads
from tests.modules.runstore.application.helpers import NOW, controller
from unlit.modules.runstore.contract import CheckpointEntry, CheckpointShown, ReadRefused, SavedEntry, ShowRunCheckpoint
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import StoreBusyError

BUSY = StoreBusyError("read", 1, 5.0)
WHEN = ShowRunCheckpoint("r1", "c1", turn_only=True)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunReads(), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        FakeRunReads({"latest_run_checkpoint": Checkpoint("r1", "c1", 2, "task", "d1", "turn", {}, NOW)}),
        WHEN,
        CheckpointShown(SavedEntry("r1", "c1", 2, CheckpointEntry("task", "d1", "turn", {}, NOW, None))),
        id="shown",
    ),
    pytest.param(
        FakeRunReads(raises={"latest_run_checkpoint": BUSY}), WHEN, ReadRefused("StoreBusyError", str(BUSY)),
        id="refused",
    ),
])
def test_show_run_checkpoint_result(given, when, then):
    assert controller(reads=given).show_run_checkpoint(when) == then


@pytest.mark.parametrize("when, asked", [
    pytest.param(ShowRunCheckpoint("r1", "c1"), ("r1", "c1", False), id="any-reason"),
    pytest.param(ShowRunCheckpoint("r2", "c9", turn_only=True), ("r2", "c9", True), id="turn-only"),
])
def test_the_checkpoint_asked_for_is_the_runs_the_cards_and_the_turn_only_flag(when, asked) -> None:
    reads = FakeRunReads()
    controller(reads=reads).show_run_checkpoint(when)
    assert reads.called("latest_run_checkpoint") == [asked]
