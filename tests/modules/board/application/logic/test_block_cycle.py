import pytest

from tests.modules.board.builders import AWAY, a_node
from unlit.modules.board.application.logic.block_cycle import closes_a_block_cycle

ACROSS = {"p1": a_node(blocked_by=("q1",)), "q1": a_node(blocked_by=("p2",), owner=AWAY), "p2": a_node()}


@pytest.mark.parametrize("card_id, blocker_id, graph, then", [
    pytest.param("b", "a", {"a": a_node(blocked_by=("b",)), "b": a_node()}, True, id="direct (brd test_core.py:135)"),
    pytest.param("c", "a", {"a": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("c",)), "c": a_node()}, True,
                 id="indirect (brd test_core.py:142)"),
    pytest.param("a", "b", {"a": a_node(), "b": a_node(), "c": a_node(blocked_by=("b",))}, False,
                 id="unrelated (brd test_core.py:151)"),
    pytest.param("a", "a", {"a": a_node()}, True, id="a card blocking itself (brd test_project_scope.py:335)"),
    pytest.param("b", "a", {"a": a_node(blocked_by=("ghost",)), "b": a_node()}, False,
                 id="an id that is not found ends its path (brd test_core.py:208)"),
    pytest.param("ghost", "a", {"a": a_node(blocked_by=("ghost",))}, True, id="unless it is the card (brd test_core.py:214)"),
    pytest.param("a", "b", {"a": a_node(), "b": a_node(blocked_by=("c",)), "c": a_node(blocked_by=("b",))}, False,
                 id="a stored cycle elsewhere ends (brd test_core.py:247)"),
    pytest.param("q1", "p1", ACROSS, True, id="through another project (brd test_project_scope.py:387)"),
    pytest.param("p2", "p1", ACROSS, True, id="through another project, longer (brd test_project_scope.py:393)"),
    pytest.param("a", "c", {"c": a_node(parent_id="a"), "a": a_node()}, False, id="containment is not followed"),
])
def test_closes_a_block_cycle(card_id, blocker_id, graph, then):
    assert closes_a_block_cycle(card_id, blocker_id, graph) is then
