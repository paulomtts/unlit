import pytest

from tests.modules.board.builders import AWAY, HOME, a_document, a_node, an_issue
from unlit.modules.board.application.logic.blocker_entries import blocker_entries
from unlit.modules.board.application.logic.derived_status import child_index
from unlit.modules.board.domain.published import Blocker

MILESTONE = {"c": a_node(blocked_by=("m",)), "m": a_node(), "s": a_node(parent_id="m"), "s1": a_node("done", "s"),
             "s2": a_node("canceled", "m")}
ISSUES = {"c": a_node(blocked_by=("i1", "i2")), "i1": an_issue("open", "Open one"), "i2": an_issue("closed", "Closed one")}


@pytest.mark.parametrize("graph, card_id, then", [
    pytest.param({"c": a_node()}, "c", (), id="no blockers"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(title="B")}, "c",
                 (Blocker("b", "card", HOME, "B", "todo", False),), id="a todo card of this project (brd test_core.py:877)"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node("done")}, "c",
                 (Blocker("b", "card", HOME, "t", "done", True),), id="a done card (brd test_core.py:882)"),
    pytest.param({"c": a_node(blocked_by=("s",)), "s": a_node(), "s1": a_node("done", "s"), "s2": a_node("merged", "s")}, "c",
                 (Blocker("s", "card", HOME, "t", "todo", True),),
                 id="a container whose children finished reads todo and is released (brd test_core.py:886)"),
    pytest.param(MILESTONE, "c", (Blocker("m", "card", HOME, "t", "todo", True),),
                 id="a milestone whose stories released (brd test_core.py:894)"),
    pytest.param({**MILESTONE, "s3": a_node(parent_id="s")}, "c", (Blocker("m", "card", HOME, "t", "todo", False),),
                 id="the same until one story gains a todo child (brd test_core.py:902)"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("i",)), "i": an_issue("open")}, "c",
                 (Blocker("b", "card", HOME, "t", "blocked", False),),
                 id="a blocked card shows its resolved status (brd test_core.py:908)"),
    pytest.param(ISSUES, "c",
                 (Blocker("i1", "issue", HOME, "Open one", "open", False), Blocker("i2", "issue", HOME, "Closed one", "closed", True)),
                 id="an open and a closed issue, in blocked_by order (brd test_core.py:916)"),
    pytest.param({"c": a_node(blocked_by=("ghost",))}, "c", (Blocker("ghost", None, None, None, "not-found", False),),
                 id="an id that is not found (brd test_core.py:930)"),
    pytest.param({"c": a_node(blocked_by=("f",)), "f": a_node(owner=AWAY)}, "c",
                 (Blocker("f", "card", AWAY, "t", "todo", False),), id="a card of another project names it (brd test_core.py:944)"),
    pytest.param({"c": a_node(blocked_by=("doc",)), "doc": a_document("Notes")}, "c",
                 (Blocker("doc", "document", HOME, "Notes", None, True),), id="a document (brd test_core.py:953)"),
    pytest.param({"a": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("a",))}, "a",
                 (Blocker("b", "card", HOME, "t", "blocked", False),), id="a stored cycle ends (brd test_core.py:961)"),
    pytest.param({"c": a_node(blocked_by=("a", "z")), "a": a_node(), "z": a_node("done")}, "c",
                 (Blocker("a", "card", HOME, "t", "todo", False), Blocker("z", "card", HOME, "t", "done", True)),
                 id="the order is the node's blocked_by"),
])
def test_blocker_entries(graph, card_id, then):
    assert blocker_entries(card_id, graph, child_index(graph)) == then
