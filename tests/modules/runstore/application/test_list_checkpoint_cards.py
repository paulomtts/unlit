"""Use case: list the cards a run saved checkpoints for."""
import pytest

from tests.fakes.fake_run_reads import FakeRunReads
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import CheckpointCardsShown, ListCheckpointCards, ReadRefused
from unlit.modules.runstore.domain.errors import StoreBusyError

BUSY = StoreBusyError("read", 1, 5.0)
WHEN = ListCheckpointCards("r1")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        FakeRunReads({"checkpoint_cards": [("c1", "task")]}), WHEN, CheckpointCardsShown((("c1", "task"),)), id="shown"
    ),
    pytest.param(
        FakeRunReads(raises={"checkpoint_cards": BUSY}), WHEN, ReadRefused("StoreBusyError", str(BUSY)), id="refused"
    ),
])
def test_list_checkpoint_cards_result(given, when, then):
    assert controller(reads=given).list_checkpoint_cards(when) == then
