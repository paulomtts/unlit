"""Unit: which turn a saved agent state runs next, and one checkpoint as written."""
import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord, NextTurn, SavedCheckpoint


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


COMMANDS = ["uv run pytest -q", "uv run ruff check"]
SEED = {"id": "subtask", "description": "fixed subtask context", "content": {"commands": COMMANDS}}


def saved(agent) -> SavedCheckpoint:
    return SavedCheckpoint(
        "run-1", "card-1", 3, CheckpointRecord("task", "d1", "turn", agent, datetime(2026, 12, 3, tzinfo=UTC), None)
    )


def pool(*items) -> dict:
    return {"name": "run-1:card-1", "context_pool": {"items": list(items)}}


@pytest.mark.parametrize("agent, expected", [
    pytest.param(pool(SEED), COMMANDS, id="a seed with commands gives them"),
    pytest.param({"name": "a"}, None, id="no pool gives none"),
    pytest.param({"context_pool": None}, None, id="a pool of none gives none"),
    pytest.param({"context_pool": {}}, None, id="a pool with no items gives none"),
    pytest.param({"context_pool": {"items": 5}}, None, id="items that are not a list give none"),
    pytest.param(pool({"id": "explore", "content": {"commands": ["x"]}}), None, id="no seed gives none"),
    pytest.param(pool({"id": "subtask", "content": ["x"]}), None, id="a content that is not a mapping gives none"),
    pytest.param(pool({"id": "subtask", "content": {}}), None, id="a seed with no commands gives none"),
    pytest.param(pool({"id": "subtask", "content": {"commands": "x"}}), None, id="commands that are not a list give none"),
    pytest.param(pool("junk", {"id": "explore"}, SEED), COMMANDS, id="items before the seed are passed over"),
    pytest.param(pool({"id": "subtask", "content": {}}, SEED), None, id="only the first seed is read"),
    pytest.param(pool({"id": "subtask", "content": {"commands": []}}), [], id="an opted-out seed gives an empty list"),
])
def test_kept_commands(agent, expected):
    assert saved(agent).kept_commands() == expected


def test_kept_commands_are_a_new_list_each_call():
    record = saved(pool(SEED))

    first = record.kept_commands()
    first.append("uv run xarch check --strict")

    assert (record.kept_commands(), SEED["content"]["commands"]) == (COMMANDS, COMMANDS)


def test_a_saved_checkpoint_is_frozen():
    record = saved(pool(SEED))

    with pytest.raises(dataclasses.FrozenInstanceError):
        record.seq = 4
