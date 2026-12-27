from dataclasses import replace
from typing import get_args

import pytest

from tests.modules.runs.builders import a_lane_outcome
from unlit.modules.runs.domain.lane import LaneEscalated, LaneKind, LaneOutcome, LaneStopped


def test_a_lane_ends_as_a_walk_does_or_stays_pending():
    assert get_args(LaneKind) == ("done", "escalated", "stopped", "pending")


def test_a_lane_outcome_has_no_base_by_default():
    outcome = LaneOutcome(kind="done", story="A", level=0)

    assert outcome.base is None
    assert (outcome.subtask, outcome.failed_phase, outcome.detail, outcome.before_phase) == (None, None, None, None)
    assert (outcome.completed, outcome.warnings, outcome.primary) == ((), (), False)
    assert replace(outcome, primary=True) == LaneOutcome(kind="done", story="A", level=0, primary=True)


def test_lane_errors_carry_their_outcome():
    escalated = a_lane_outcome("escalated", "A", subtask="a1", detail="red")
    stopped = a_lane_outcome("stopped", "B", subtask="b1")

    raised = LaneEscalated(escalated)
    parked = LaneStopped(stopped)

    assert raised.outcome is escalated
    assert parked.outcome is stopped
    assert isinstance(raised, Exception) and isinstance(parked, Exception)
    assert not isinstance(raised, LaneStopped)
    assert not isinstance(parked, LaneEscalated)


@pytest.mark.parametrize("error, message", [
    pytest.param(LaneEscalated(LaneOutcome(kind="escalated", story="A", level=0, subtask="a1", detail="red")),
                 "story A escalated at a1: red", id="an escalation names its subtask and detail"),
    pytest.param(LaneStopped(LaneOutcome(kind="stopped", story="B", level=0, subtask="b1")),
                 "story B stopped before b1", id="a stop names the subtask it stopped before"),
])
def test_a_lane_error_message_names_the_story_and_the_subtask(error, message):
    assert str(error) == message
