from pathlib import Path

import pytest

from tests.modules.runs.builders import a_card, a_milestone_root
from unlit.modules.runs.application.logic.blocker_base import (
    blockers_below,
    lacking_text,
    nothing_left_text,
    rebuild_steps,
    taken_out_text,
)
from unlit.modules.runs.domain.own_runs import OwnRun, OwnRuns
from unlit.modules.runs.domain.published import CardNode


def finished(id: str, *blocked_by: str, status: str = "done") -> CardNode:
    return a_milestone_root(id, blocked_by=list(blocked_by), status=status, children=[a_card(f"{id}1", "done")])


def ran(*ids: str, status: str = "done") -> OwnRuns:
    return OwnRuns(tuple(OwnRun(f"r-{id}", id, f"p-{id}", status, live=False) for id in ids))


@pytest.mark.parametrize("cards, own, also_open, expected", [
    pytest.param([finished("c", "b"), finished("b", "a"), finished("a")], ran("a", "b", "c"), (), [("b", "c"), ("a", "b")],
                 id="a chain, the nearest first"),
    pytest.param([finished("c", "b"), finished("b", "a", status="merged"), finished("a")], ran("a", "b", "c"), (), [],
                 id="a landed one ends the walk"),
    pytest.param([finished("c", "b"), finished("b", "a"), finished("a")], ran("a", "c"), (), [], id="one with no own run ends it"),
    pytest.param([finished("c", "b"), finished("b", "a"), finished("a")], ran("a", "b", "c"), ("b",), [], id="an open one ends it"),
    pytest.param([finished("c", "b", "a"), finished("b", "a"), finished("a")], ran("a", "b", "c"), (), [("b", "c"), ("a", "c")],
                 id="each once"),
    pytest.param([finished("c", "b"), finished("b", "c")], ran("b", "c"), (), [("b", "c")], id="a cycle ends"),
    pytest.param([finished("c", "gone")], ran("gone", "c"), (), [], id="a blocker off the board"),
])
def test_the_milestones_whose_work_a_finished_one_must_hold(cards, own, also_open, expected):
    found = blockers_below(cards[0], {card.id: card for card in cards}, own, also_open)

    assert [(below.id, above.id) for below, above in found] == expected


def test_the_steps_quote_each_path_of_the_repository():
    assert rebuild_steps(Path("/my repo"), "p-integrate", "p-integrate-old", "unlit run --milestone m") == (
        "do these steps in order. 1. If the folder '/my repo/.claude/worktrees/p-integrate' exists: `git -C '/my repo' worktree"
        " move '/my repo/.claude/worktrees/p-integrate' '/my repo/.claude/worktrees/p-integrate-old'`. 2. `git -C '/my repo'"
        " branch -m p-integrate p-integrate-old`. 3. `unlit run --milestone m`. What was done by hand on the old branch stays"
        " on p-integrate-old"
    )


@pytest.mark.parametrize("keep, said", [
    pytest.param(None, "", id="no single card to set"),
    pytest.param("card x", ". To keep that work instead, set card x to `done` again", id="one card to set"),
])
def test_work_taken_out_is_told_with_the_steps_and_the_way_to_keep_it(keep, said):
    assert taken_out_text(finished("a"), "p-integrate", ["the work of card x", "the work of card y"], "STEPS", keep) == (
        "whose branch p-integrate still holds the work of card x and the work of card y: nothing is lost, and nothing was"
        f" changed. To join the milestone again without it, STEPS{said}. Or mark a merged if its work has landed"
    )


@pytest.mark.parametrize("below, said", [([], ""), (["z", "y"], ", and block what waits for it by z, y instead")])
def test_a_milestone_with_nothing_left_is_to_be_canceled_and_its_own_blockers_kept(below, said):
    assert nothing_left_text(finished("a"), "p-integrate", ["the work of card x"], below) == (
        "whose branch p-integrate still holds the work of card x, and no card of it is in play any more: cancel milestone a to"
        f" go on without its work{said}, or mark it merged if its work has landed"
    )


@pytest.mark.parametrize("above, status, whose, first", [
    pytest.param("c", "done", "whose", "", id="its own branch"),
    pytest.param("b", "done", "which is built on milestone b, whose", "", id="the branch of one under it"),
    pytest.param("c", "escalated", "whose", "first run milestone a again until it ends `done`, with `unlit run --milestone a"
                 " --branch-prefix p-a`; then ", id="a blocker that failed is run first"),
])
def test_a_milestone_built_without_its_blocker_is_told_with_both_names(above, status, whose, first):
    assert lacking_text(finished("c"), finished(above), finished("a"), ran("a", status=status), "p", "STEPS") == (
        f"{whose} branch p-integrate does not hold p-a-integrate, the result of milestone a it is blocked by: nothing was"
        f" changed. To join milestone {above} again on it, {first}STEPS. Or mark a merged if its work has landed"
    )
