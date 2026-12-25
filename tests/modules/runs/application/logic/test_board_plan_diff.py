from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.board_plan_diff import board_plan_diff
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode


def a_milestone(card_id: str, *blocked_by: str) -> CardNode:
    return CardNode(id=card_id, title=f"Milestone {card_id}", status="todo", blocked_by=list(blocked_by))


def a_plan(*milestones: CardNode, bases: dict[str, str] | None = None) -> BoardPreflight:
    return BoardPreflight(
        root=Path("."),
        base_branch="dev",
        max_concurrent=1,
        levels=[list(milestones)],
        milestones=list(milestones),
        prefixes={},
        bases={card.id: "dev" for card in milestones} | (bases or {}),
        levels_payload=[],
    )


def a_change(change: str, milestone_id: str, detail: str = "") -> dict[str, str]:
    return {"change": change, "milestone_id": milestone_id, "detail": detail}


@pytest.mark.parametrize("old, new, started, expected", [
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        a_plan(a_milestone("m1"), a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        [],
        [],
        id="same",
    ),
    pytest.param(
        a_plan(),
        a_plan(),
        [],
        [],
        id="empty_plans",
    ),
    pytest.param(
        a_plan(a_milestone("m1")),
        a_plan(a_milestone("m1"), a_milestone("m3"), a_milestone("m2")),
        [],
        [a_change("joined", "m3"), a_change("joined", "m2")],
        id="joined",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3")),
        a_plan(a_milestone("m4"), a_milestone("m2")),
        [],
        [a_change("joined", "m4"), a_change("dropped", "m1"), a_change("dropped", "m3")],
        id="dropped",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2")),
        a_plan(a_milestone("m2")),
        ["m1"],
        [],
        id="dropped_but_started",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3")),
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3", "m2", "m1")),
        [],
        [a_change("edges", "m3", "m1, m2")],
        id="edge_added",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2", "m1")),
        a_plan(a_milestone("m1"), a_milestone("m2")),
        [],
        [a_change("edges", "m2", "")],
        id="edge_removed",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3", "m1", "m2")),
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3", "m2", "m1", "m2")),
        [],
        [],
        id="blockers_reordered_is_silent",
    ),
    pytest.param(
        a_plan(a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        a_plan(a_milestone("m2", "m1")),
        [],
        [a_change("base", "m2", "m1-integrate -> dev")],
        id="base_moved_to_the_base_branch",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2")),
        a_plan(a_milestone("m1"), a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        [],
        [a_change("edges", "m2", "m1"), a_change("base", "m2", "dev -> m1-integrate")],
        id="edges_then_base",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        a_plan(a_milestone("m2"), a_milestone("m5")),
        ["m2", "m5", "m9"],
        [a_change("dropped", "m1")],
        id="started_is_silent",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3"), a_milestone("m3")),
        a_plan(a_milestone("m2", "m1"), a_milestone("m2"), a_milestone("m1")),
        [],
        [a_change("edges", "m2", "m1"), a_change("dropped", "m3")],
        id="a_card_given_twice_is_read_once_at_its_first_place",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2", "m1"), a_milestone("m2")),
        a_plan(a_milestone("m1"), a_milestone("m2", "m1")),
        [],
        [],
        id="an_old_card_given_twice_is_read_at_its_first_place",
    ),
    pytest.param(
        replace(a_plan(a_milestone("m1"), a_milestone("m2")), bases={}),
        a_plan(a_milestone("m1"), a_milestone("m2"), bases={"m2": "m1-integrate"}),
        [],
        [a_change("base", "m2", "dev -> m1-integrate")],
        id="a_missing_base_reads_as_the_base_branch",
    ),
])
def test_board_plan_diff(old, new, started, expected):
    old_before, new_before = deepcopy(old), deepcopy(new)

    assert board_plan_diff(old, new, started) == expected
    assert (old, new) == (old_before, new_before)
