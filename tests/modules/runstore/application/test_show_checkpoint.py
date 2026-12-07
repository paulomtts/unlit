"""Use case: show the held run's latest checkpoint of a card."""
from datetime import UTC, datetime

import pytest

from tests.fakes.fake_run_holds import FakeRunHolds
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import CheckpointEntry, CheckpointShown, RecordRefused, SavedEntry, ShowCheckpoint
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import NoRunOpenError

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
WHEN = ShowCheckpoint("c1", turn_only=True)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunHolds(), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        FakeRunHolds({"latest_checkpoint": Checkpoint("r1", "c1", 2, "task", "d1", "turn", {}, AT)}),
        WHEN,
        CheckpointShown(SavedEntry("r1", "c1", 2, CheckpointEntry("task", "d1", "turn", {}, AT, None))),
        id="shown",
    ),
    pytest.param(
        FakeRunHolds(raises={"latest_checkpoint": NoRunOpenError()}), WHEN, RecordRefused("NoRunOpenError", NO_RUN),
        id="refused no run",
    ),
])
def test_show_checkpoint_result(given, when, then):
    assert controller(holds=given).show_checkpoint(when) == then


def test_the_checkpoint_asked_for_is_the_cards_and_the_turn_only_flag() -> None:
    holds = FakeRunHolds()
    controller(holds=holds).show_checkpoint(WHEN)
    assert holds.called("latest_checkpoint") == [("c1", True)]
