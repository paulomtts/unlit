import pytest

from unlit.modules.board.application.logic.deletion_order import deletion_order
from unlit.modules.board.domain.published import Card

DEPTH = 3000


def _card(id: str, parent_id: str | None = None) -> Card:
    return Card(id=id, title="t", description=None, status="todo", parent_id=parent_id, created_at="t", updated_at="t")


CHAIN = (_card("n0"), *(_card(f"n{i}", f"n{i - 1}") for i in range(1, DEPTH)))


@pytest.mark.parametrize("card_id, cards, then", [
    pytest.param("a", (_card("a"),), ("a",), id="a leaf is itself (brd test_core.py:337)"),
    pytest.param("a", (_card("a"), _card("b", "a")), ("b", "a"), id="a child goes first"),
    pytest.param("a", (_card("a"), _card("b", "a"), _card("c", "a")), ("b", "c", "a"), id="siblings oldest first"),
    pytest.param("p", (_card("p"), _card("a", "p"), _card("b", "p"), _card("g", "a")), ("g", "a", "b", "p"),
                 id="a sibling's subtree before the next sibling"),
    pytest.param("a", (_card("p"), _card("a", "p"), _card("s", "p"), _card("k", "a")), ("k", "a"),
                 id="only the card's own subtree"),
    pytest.param("p", (_card("p"), _card("c", "p"), _card("g", "c")), ("g", "c", "p"),
                 id="a grandchild before its parent (brd test_core.py:357)"),
    pytest.param("x", (_card("a"),), ("x",), id="a card not among the cards"),
    pytest.param("a", (_card("a", "b"), _card("b", "a")), ("b", "a"), id="a stored cycle ends"),
    pytest.param("n0", CHAIN, tuple(f"n{i}" for i in reversed(range(DEPTH))), id="a chain deeper than the recursion limit"),
])
def test_deletion_order(card_id, cards, then):
    assert deletion_order(card_id, cards) == then
