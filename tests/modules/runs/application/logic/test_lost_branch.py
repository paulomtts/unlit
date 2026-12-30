"""Unit: what a person can do about a card's branch that no longer exists."""

import pytest

from tests.modules.runs.builders import a_plan_id
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.lost_branch import lost_branch_text
from unlit.modules.runs.domain.published import CardNode


def a_card(n: int, status: str, *blockers: int) -> CardNode:
    return CardNode(id=a_plan_id(n), title=f"card {n}", status=status, blocked_by=[a_plan_id(each) for each in blockers])


def text(n: int, leave: str) -> str:
    return (
        f"branch m1/task-x-{short_id(a_plan_id(n))} of card {a_plan_id(n)} is gone: bring it back, or set the card to `todo`"
        f" to build it again{leave}, then `unlit resume r1`"
    )


@pytest.mark.parametrize("cards, expected", [
    pytest.param([a_card(1, "done")], text(1, ", or cancel it to go on without it"), id="the last card"),
    pytest.param([a_card(1, "done"), a_card(2, "todo", 1)],
                 text(1, ", or cancel it and block the next card by the one before it instead to go on without it"),
                 id="a card another one is blocked by"),
    pytest.param([a_card(1, "canceled"), a_card(2, "todo", 1)],
                 text(1, ", or block the next card by the one before it instead to go on without it"),
                 id="a canceled card another one is blocked by"),
    pytest.param([a_card(1, "done"), a_card(2, "Canceled", 1)], text(1, ", or cancel it to go on without it"),
                 id="a card only a canceled one is blocked by"),
    pytest.param([a_card(1, "canceled")],
                 text(1, ", or when `origin` does not hold it either, leave it canceled to go on without it"), id="a canceled card"),
    pytest.param([a_card(1, "todo")], None, id="an open card, never built"),
    pytest.param([a_card(2, "done")], None, id="no card of the milestone"),
])
def test_lost_branch_text(cards, expected):
    story = CardNode(id=a_plan_id(9), title="story", status="in_progress", children=cards)
    root = CardNode(id=a_plan_id(8), title="milestone", status="in_progress", children=[story])

    assert lost_branch_text(root, f"m1/task-x-{short_id(a_plan_id(1))}", "r1") == expected
