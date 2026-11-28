import pytest

from unlit.modules.board.application.logic.parent_cycle import closes_a_cycle


@pytest.mark.parametrize("card_id, new_parent_id, parents, then", [
    pytest.param("a", "a", {"a": None}, True, id="a card as its own parent"),
    pytest.param("a", "b", {"a": None, "b": "a"}, True, id="direct: the new parent is its child (brd test_core.py:116)"),
    pytest.param("a", "c", {"a": None, "b": "a", "c": "b"}, True, id="indirect: a grandchild (brd test_core.py:122)"),
    pytest.param("a", "b", {"a": None, "b": None}, False, id="unrelated cards (brd test_core.py:129)"),
    pytest.param("b", "c", {"a": None, "b": "a", "c": "a"}, False, id="moving under a sibling"),
    pytest.param("c", "a", {"a": None, "b": "a", "c": "b"}, False, id="moving under its own ancestor's ancestor"),
    pytest.param("a", "ghost", {"a": None}, False, id="a new parent that is not a card (brd test_core.py:242)"),
    pytest.param("a", "x", {"a": None, "x": "y", "y": "x"}, True, id="a stored cycle not through the card fails closed"),
])
def test_closes_a_cycle(card_id, new_parent_id, parents, then):
    assert closes_a_cycle(card_id, new_parent_id, parents) is then
