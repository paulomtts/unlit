import pytest

from tests.modules.board.builders import AWAY, GHOST, I1_ID, I2_ID, a_card, a_node, an_issue
from unlit.modules.board.application.logic.ready_cards import ready_cards
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card


def _c(card_id: str, second: int, status: str = "todo", parent_id: str | None = None) -> Card:
    return a_card(id=card_id, title=card_id.upper(), status=status, parent_id=parent_id,
                  created_at=f"2026-01-01T00:00:{second:02d}+00:00")


def _graph(cards: tuple[Card, ...], edges: tuple[tuple[str, str], ...], others: tuple[tuple[str, Node], ...]) -> dict[str, Node]:
    nodes = {card.id: a_node(card.status, card.parent_id, tuple(sorted(by for blocked, by in edges if blocked == card.id)),
                             title=card.title)
             for card in cards}
    return {**dict(others), **nodes}


@pytest.mark.parametrize("parent_id, cards, edges, others, then", [
    pytest.param(None, (), (), (), (), id="an empty project"),
    pytest.param(None, (_c("a", 1), _c("b", 2), _c("k", 3)), (("b", "k"),), (), ("a", "k"),
                 id="unblocked todo, oldest first, minus the blocked (brd test_core.py:450)"),
    pytest.param(None, (_c("a", 1, "in_progress"), _c("b", 2, "done"), _c("c", 3)), (), (), ("c",),
                 id="in progress and done are left out (brd test_core.py:460)"),
    pytest.param(None, (_c("a", 1, "merged"), _c("b", 2, "canceled"), _c("c", 3, "archived")), (), (), (),
                 id="merged, canceled, archived are left out"),
    pytest.param(None, (_c("e", 1), _c("c", 2, parent_id="e")), (), (), ("c",),
                 id="a container is left out, its child kept (brd test_core.py:535)"),
    pytest.param(None, (_c("e", 1), _c("c", 2, "done", "e")), (), (), (),
                 id="a container of finished children is still left out"),
    pytest.param(None, (_c("m", 1), _c("a", 2, parent_id="m"), _c("a1", 3, parent_id="a")), (), (), ("a1",),
                 id="only leaves, at any depth"),
    pytest.param(None, (_c("s", 1), _c("k", 2), _c("t", 3, parent_id="s")), (("s", "k"),), (), ("k",),
                 id="a child of a blocked parent is left out (brd test_cli.py:754)"),
    pytest.param(None, (_c("s", 1), _c("f", 2, "done", "s"), _c("g", 3, "done", "s"), _c("d", 4)), (("d", "s"),), (), ("d",),
                 id="a dependent of a finished container is ready, the container is not (brd test_core.py:818)"),
    pytest.param(None, (_c("c", 1),), (("c", GHOST),), (), (), id="a blocker not found holds back"),
    pytest.param(None, (_c("c", 1), _c("d", 2)), (("c", I1_ID), ("d", I2_ID)),
                 ((I1_ID, an_issue("open")), (I2_ID, an_issue("closed"))), ("d",),
                 id="an open issue holds back, a closed one releases (brd test_issues.py:72-75)"),
    pytest.param(None, (_c("c", 1), _c("d", 2)), (("c", "f1"), ("d", "f2")),
                 (("f1", a_node(owner=AWAY)), ("f2", a_node("done", owner=AWAY))), ("d",),
                 id="a foreign blocker counts (brd test_project_scope.py:441)"),
    pytest.param("m", (_c("m", 1), _c("a", 2, parent_id="m"), _c("b", 3, parent_id="m"), _c("a1", 4, parent_id="a")),
                 (("b", "a"),), (), ("a",), id="ready direct children (brd test_core.py:542)"),
    pytest.param("s", (_c("s", 1), _c("t", 2, parent_id="s"), _c("u", 3, parent_id="t")), (), (), ("t",),
                 id="a child with children is kept (brd test_core.py:554)"),
    pytest.param("s", (_c("s", 1), _c("k", 2), _c("t", 3, parent_id="s")), (("t", "k"),), (), (),
                 id="blocked children are left out (brd test_core.py:563)"),
    pytest.param("s", (_c("s", 1), _c("a", 2, "done", "s"), _c("b", 3, "in_progress", "s"), _c("c", 4, parent_id="s")),
                 (), (), ("c",), id="children not todo are left out"),
    pytest.param("s", (_c("s", 1), _c("b", 2, parent_id="s"), _c("a", 3, parent_id="s")), (), (), ("b", "a"),
                 id="children oldest first"),
    pytest.param("s", (_c("s", 1), _c("k", 2), _c("t", 3, parent_id="s")), (("s", "k"),), (), (),
                 id="children of a blocked parent are left out"),
    pytest.param("s", (_c("s", 1),), (), (), (), id="a parent with no children"),
    pytest.param("s", (_c("s", 1, "done"), _c("t", 2, parent_id="s")), (), (), ("t",),
                 id="a parent stored done does not hold back its children"),
    pytest.param("s", (_c("s", 1), _c("t", 2, parent_id="s"), _c("u", 3, parent_id="s")), (("t", GHOST),), (), ("u",),
                 id="a not-found blocker holds back a child under --parent"),
])
def test_ready_cards(parent_id, cards, edges, others, then):
    assert tuple(card.id for card in ready_cards(parent_id, cards, _graph(cards, edges, others))) == then
