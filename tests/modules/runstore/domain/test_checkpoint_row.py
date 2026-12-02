import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

FLOOR = TurnFloor(phase="spec", loop=1, source_run="run-0", floor=3)


def _checkpoint(floor: TurnFloor | None = None) -> Checkpoint:
    return Checkpoint(
        run_id="run-a",
        card_id="card-a",
        seq=0,
        workflow="task",
        digest="d",
        reason="turn",
        agent={"a": 1},
        saved_at=NOW,
        floor=floor,
    )


@pytest.mark.parametrize("value", [
    pytest.param(FLOOR, id="turn-floor"),
    pytest.param(_checkpoint(), id="checkpoint"),
])
def test_the_values_are_frozen(value: object):
    first = dataclasses.fields(value)[0].name
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, first, None)


def test_a_checkpoint_has_no_floor_unless_given_and_equal_fields_are_equal():
    bare = Checkpoint(
        run_id="run-a", card_id="card-a", seq=0, workflow="task", digest="d", reason="turn", agent={"a": 1}, saved_at=NOW
    )
    assert (bare.floor, bare == _checkpoint(), bare is _checkpoint(), _checkpoint(FLOOR) == bare) == (
        None,
        True,
        False,
        False,
    )
