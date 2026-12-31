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
    pytest.param([a_card(1, "todo")], None, id="an open card of an open story"),
    pytest.param([a_card(2, "done")], None, id="no card of the milestone"),
])
def test_lost_branch_text(cards, expected):
    story = CardNode(id=a_plan_id(9), title="story", status="in_progress", children=cards)
    root = CardNode(id=a_plan_id(8), title="milestone", status="in_progress", children=[story])

    assert lost_branch_text(root, f"m1/task-x-{short_id(a_plan_id(1))}", "r1") == expected


@pytest.mark.parametrize("others, renamed", [
    pytest.param(("m1/task-b-0000000b", "m1/task-newer-00000001", "m1/task-older-00000001"), "m1/task-newer-00000001",
                 id="the newest branch of the card"),
    pytest.param(("m2/task-old-00000001", "m1/backup-00000001"), None, id="no branch of the card under the prefix"),
])
def test_a_renamed_card_is_named_with_the_branch_that_holds_its_work(others, renamed):
    story = CardNode(id=a_plan_id(9), title="story", status="in_progress", children=[a_card(1, "done")])
    root = CardNode(id=a_plan_id(8), title="milestone", status="in_progress", children=[story])

    found = lost_branch_text(root, "m1/task-x-00000001", "r1", others)

    assert found == (text(1, ", or cancel it to go on without it") if renamed is None else (
        f"card {a_plan_id(1)} was renamed after it was built, and its work is on branch {renamed}: give the card the title it"
        " had then, or set it to `todo` to build it again under its new title, then `unlit resume r1`"
    ))


def test_an_open_card_of_a_done_story_is_told_with_its_story():
    story = CardNode(id=a_plan_id(9), title="story", status="done", children=[a_card(1, "todo")])
    root = CardNode(id=a_plan_id(8), title="milestone", status="in_progress", children=[story])

    assert lost_branch_text(root, "m1/task-x-00000001", "r1") == (
        f"card {a_plan_id(1)} is open and was never built, because its story {a_plan_id(9)} is done: set the story to `todo`, then"
        " `unlit resume r1`"
    )
