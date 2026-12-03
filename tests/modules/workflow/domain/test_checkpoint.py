"""Unit: which turn a saved agent state runs next, and one checkpoint as written."""
import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord, NextTurn


def turn(phase, loop=0):
    return {"kwargs": {"phase": phase, "loop": loop}}


@pytest.mark.parametrize("state, expected", [
    pytest.param({"current_turn": turn("b", 1), "queue": [turn("c")]}, NextTurn("b", 1),
                 id="the turn in flight, even with a queue"),
    pytest.param({"current_turn": None, "queue": [turn("c", 2), turn("d")]}, NextTurn("c", 2),
                 id="no turn in flight is the queue head"),
    pytest.param({"current_turn": None, "queue": []}, None, id="neither is none"),
    pytest.param({}, None, id="missing keys are empty"),
    pytest.param({"queue": [turn("c")]}, NextTurn("c", 0), id="a missing current turn is the queue head"),
])
def test_next_turn_of_a_state(state, expected):
    assert NextTurn.of(state) == expected


@pytest.mark.parametrize("state", [
    pytest.param({"current_turn": {"kwargs": {"loop": 0}}}, id="no phase"),
    pytest.param({"current_turn": None, "queue": [{"kwargs": {"phase": "a"}}]}, id="no loop"),
    pytest.param({"current_turn": {"tool_name": "a"}}, id="no kwargs"),
])
def test_a_turn_without_its_phase_is_a_key_error(state):
    with pytest.raises(KeyError):
        NextTurn.of(state)


def test_a_checkpoint_record_is_frozen():
    record = CheckpointRecord(
        "floors", "d1", "turn", {"name": "a"}, datetime(2026, 9, 26, tzinfo=UTC), Adoption("explore", 0, "r", 1)
    )

    with pytest.raises(dataclasses.FrozenInstanceError):
        record.reason = "parked"  # type: ignore[misc]
