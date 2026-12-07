from datetime import UTC, datetime

from unlit.modules.runstore.application.logic.holders import holder_entry, saved_entry
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import CheckpointEntry, FloorEntry, HolderEntry, SavedEntry

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)


def test_a_lease_row_is_its_holder() -> None:
    row = LeaseRow("r1", "t1", 41, "box", AT, AT, True)
    assert holder_entry(row) == HolderEntry("r1", 41, "box", AT)


def test_a_checkpoint_row_is_its_saved_entry_with_its_floor() -> None:
    row = Checkpoint("r1", "c1", 3, "task", "d1", "turn", {"name": "a"}, AT, TurnFloor("implement", 0, "r0", 2))
    assert saved_entry(row) == SavedEntry(
        "r1", "c1", 3, CheckpointEntry("task", "d1", "turn", {"name": "a"}, AT, FloorEntry("implement", 0, "r0", 2))
    )


def test_a_checkpoint_row_without_a_floor_has_none() -> None:
    row = Checkpoint("r1", "c1", 0, "task", "d1", "done", {}, AT)
    assert saved_entry(row).checkpoint.floor is None
