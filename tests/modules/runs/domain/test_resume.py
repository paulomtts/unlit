from tests.modules.runs.builders import a_checkpoint
from unlit.modules.runs.domain.resume import REOPENED_STATUSES, OpenCard, RunCheckpoint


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
