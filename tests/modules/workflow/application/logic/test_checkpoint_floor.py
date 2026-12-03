"""Unit: which agent-phase turn a checkpoint carries a floor for."""
from collections.abc import Mapping

import pytest

from unlit.modules.workflow.application.logic.checkpoint_floor import floor_turn
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow


def commit():
    return {}


FLOORS = Workflow("floors", (AgentPhase("explore", "explorer", (), None), Step("commit", commit)))


def turn(phase, loop=0):
    return {"kwargs": {"phase": phase, "loop": loop}}


def current(phase, loop=0):
    return {"current_turn": turn(phase, loop), "queue": []}


EMPTY = {"current_turn": None, "queue": []}


@pytest.mark.parametrize("state, reason, expected", [
    pytest.param(current("explore"), "turn", NextTurn("explore", 0), id="an agent turn in flight"),
    pytest.param({"current_turn": None, "queue": [turn("explore", 1), turn("commit", 1)]}, "parked",
                 NextTurn("explore", 1), id="a parked queue head"),
    pytest.param({"current_turn": turn("commit"), "queue": [turn("explore")]}, "turn", None,
                 id="the turn in flight wins over the queue head"),
    pytest.param({"current_turn": None, "queue": [turn("commit")]}, "parked", None, id="a step head"),
    pytest.param(current("gone"), "turn", None, id="an unknown phase"),
    pytest.param(EMPTY, "turn", None, id="no next turn, turn"),
    pytest.param(EMPTY, "parked", None, id="no next turn, parked"),
    pytest.param(current("explore"), "done", None, id="an after-run row, done"),
    pytest.param(current("explore"), "escalated", None, id="an after-run row, escalated"),
])
def test_floor_turn(state, reason, expected):
    assert floor_turn(state, reason, FLOORS) == expected


class Unreadable(Mapping):
    def __getitem__(self, key):
        raise AssertionError(f"the state was read: {key!r}")

    def __iter__(self):
        raise AssertionError("the state was iterated")

    def __len__(self):
        raise AssertionError("the state was measured")


def test_an_after_run_row_never_reads_the_state():
    assert floor_turn(Unreadable(), "done", FLOORS) is None
