from datetime import UTC, datetime

from tests.modules.runs.builders import a_checkpoint
from unlit.modules.runs.domain.resume import REOPENED_STATUSES, CheckpointFloor, OpenCard, RunCheckpoint


def test_reopened_statuses_are_stopped_escalated_and_started():
    assert REOPENED_STATUSES == ("stopped", "escalated", "started")


def test_a_checkpoint_and_an_open_card_are_equal_by_value():
    agent = {"current_turn": {"kwargs": {"phase": "plan", "loop": 0}}, "queue": []}
    checkpoint = RunCheckpoint(run_id="r1", card_id="c1", seq=3, workflow="task", digest="d", reason="turn", agent=agent)

    assert (
        checkpoint == a_checkpoint("c1", 3, "turn", phase="plan", digest="d"),
        checkpoint == a_checkpoint("c1", 4, "turn", phase="plan", digest="d"),
        OpenCard("c1", "task") == OpenCard("c1", "task"),
        OpenCard("c1", "task") == OpenCard("c1", "integrate"),
    ) == (True, False, True, False)


def test_a_checkpoint_names_no_saved_time_and_no_floor_unless_given() -> None:
    bare = RunCheckpoint(run_id="r1", card_id="c1", seq=0, workflow="task", digest="d1", reason="turn", agent={})
    at = datetime(2026, 12, 4, tzinfo=UTC)
    full = RunCheckpoint(
        run_id="r1", card_id="c1", seq=0, workflow="task", digest="d1", reason="turn", agent={}, saved_at=at,
        floor=CheckpointFloor("implement", 0, "r0", 2),
    )
    assert ((bare.saved_at, bare.floor), (full.saved_at, full.floor)) == (
        (None, None), (at, CheckpointFloor("implement", 0, "r0", 2))
    )
