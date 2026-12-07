from tests.modules.runs.builders import a_lane_outcome
from unlit.modules.runs.application.logic.lane_rows import escalation_row, stopped_row


def test_stopped_row_lists_the_story_the_subtask_and_the_phase_it_parked_before():
    outcome = a_lane_outcome("escalated", "A", level=3, subtask="a2", before_phase="implement", detail="ignored")

    row = stopped_row(outcome)

    assert row == {"story": "A", "subtask": "a2", "before_phase": "implement"}
    assert list(row) == ["story", "subtask", "before_phase"]


def test_escalation_row_lists_level_story_subtask_failed_phase_and_detail():
    outcome = a_lane_outcome("stopped", "B", level=2, subtask="b1", failed_phase="review", detail="x", before_phase="plan")

    row = escalation_row(outcome)

    assert row == {"level": 2, "story": "B", "subtask": "b1", "failed_phase": "review", "detail": "x"}
    assert list(row) == ["level", "story", "subtask", "failed_phase", "detail"]
