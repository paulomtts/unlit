import pytest

from tests.modules.board.builders import AWAY, a_document, a_node, an_issue
from unlit.modules.board.application.logic.derived_status import child_index, is_released, resolve_status

RELEASING = ("done", "merged", "canceled", "archived")
DEPTH = 100
CHAIN = {**{f"n{i}": a_node(blocked_by=(f"n{i + 1}",)) for i in range(DEPTH)}, f"n{DEPTH}": a_node()}
CYCLE = {"a": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("a",))}
CYCLE_AND_GHOST = {"a": a_node(blocked_by=("b", "ghost")), "b": a_node(blocked_by=("a",))}
STORY = {"s": a_node(), "s1": a_node("done", "s"), "s2": a_node("merged", "s"), "s3": a_node("canceled", "s"),
         "s4": a_node("archived", "s"), "d": a_node(blocked_by=("s",))}
MILESTONE = {"m": a_node(), "s1": a_node(parent_id="m"), "s1a": a_node("done", "s1"), "s2": a_node(parent_id="m"),
             "s2a": a_node("done", "s2"), "s2b": a_node(parent_id="s2"), "d": a_node(blocked_by=("m",))}
HELD_CONTAINER = {"x": a_node(), "s": a_node(blocked_by=("x",)), "s1": a_node("done", "s"), "d": a_node(blocked_by=("s",))}
DEPENDENT_CHILD = {"s": a_node(), "s1": a_node(parent_id="s", blocked_by=("a",)), "a": a_node(blocked_by=("s",))}
PARENT_CYCLE = {"p": a_node(parent_id="q"), "q": a_node(parent_id="p"), "d": a_node(blocked_by=("p",))}


@pytest.mark.parametrize("graph, card_id, then", [
    pytest.param({"c": a_node()}, "c", "todo", id="no blockers (brd test_core.py:29)"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node()}, "c", "blocked", id="a todo blocker (brd test_core.py:35)"),
    *[pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(status)}, "c", "todo",
                   id=f"a {status} blocker releases it (brd test_core.py:43,665)") for status in RELEASING],
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("a",)), "a": a_node(blocked_by=("z",)), "z": a_node()},
                 "c", "blocked", id="a transitively blocked blocker (brd test_core.py:51)"),
    pytest.param({"c": a_node("in_progress", blocked_by=("b",)), "b": a_node()}, "c", "in_progress",
                 id="in_progress ignores its blockers (brd test_core.py:61)"),
    *[pytest.param({"c": a_node(status, blocked_by=("ghost",))}, "c", status, id=f"a stored {status} is kept whatever blocks it")
      for status in RELEASING],
    pytest.param({"p": a_node(blocked_by=("b",)), "b": a_node(), "c": a_node(parent_id="p")}, "c", "blocked",
                 id="a child of a blocked parent (brd test_core.py:69)"),
    pytest.param({"g": a_node(blocked_by=("b",)), "b": a_node(), "p": a_node(parent_id="g"), "c": a_node(parent_id="p")},
                 "c", "blocked", id="a grandchild of a blocked grandparent (brd test_core.py:79)"),
    pytest.param({"p": a_node(), "c": a_node(parent_id="p")}, "c", "todo", id="a child of an unblocked parent (brd test_core.py:90)"),
    pytest.param({"p": a_node("in_progress", blocked_by=("b",)), "b": a_node(), "c": a_node(parent_id="p")}, "c", "todo",
                 id="a child of an in_progress parent that has blockers (brd test_core.py:98)"),
    pytest.param({"p": a_node(blocked_by=("b",)), "b": a_node(), "c": a_node("in_progress", "p")}, "c", "in_progress",
                 id="an in_progress child of a blocked parent (brd test_core.py:106)"),
    pytest.param({"c": a_node(parent_id="missing")}, "c", "todo", id="a parent that is no node is ignored"),
    pytest.param({"c": a_node(parent_id="i"), "i": an_issue("open")}, "c", "todo", id="a parent that is not a card is ignored"),
    pytest.param({"c": a_node(blocked_by=("ghost",))}, "c", "blocked", id="a blocker that is not found (brd test_core.py:161)"),
    pytest.param({"c": a_node(blocked_by=("d", "ghost", "i")), "d": a_node("done"), "i": an_issue("closed")}, "c", "blocked",
                 id="a not-found blocker wins over released ones (brd test_core.py:167)"),
    pytest.param({"c": a_node(blocked_by=("d", "i")), "d": a_node("done"), "i": an_issue("closed")}, "c", "todo",
                 id="the same without it (brd test_core.py:174)"),
    pytest.param({"p": a_node(blocked_by=("ghost",)), "c": a_node(parent_id="p")}, "c", "blocked",
                 id="a not-found blocker on the parent (brd test_core.py:180)"),
    pytest.param({"x": a_node("done", blocked_by=("ghost",)), "y": a_node(blocked_by=("x",))}, "y", "todo",
                 id="a done card with a not-found blocker releases (brd test_core.py:191)"),
    pytest.param(CYCLE, "a", "blocked", id="a stored cycle ends blocked (brd test_core.py:233)"),
    pytest.param(CYCLE_AND_GHOST, "a", "blocked", id="a stored cycle with a not-found blocker, one end (brd test_core.py:198)"),
    pytest.param(CYCLE_AND_GHOST, "b", "blocked", id="a stored cycle with a not-found blocker, other end (brd test_core.py:198)"),
    pytest.param({"c": a_node(blocked_by=("i",)), "i": an_issue("open")}, "c", "blocked",
                 id="an open issue (brd test_core.py:916, test_project_scope.py:363)"),
    pytest.param({"c": a_node(blocked_by=("i",)), "i": an_issue("closed")}, "c", "todo", id="a closed issue"),
    pytest.param({"c": a_node(blocked_by=("doc",)), "doc": a_document()}, "c", "todo",
                 id="a document never blocks (brd test_core.py:953)"),
    pytest.param({"c": a_node(blocked_by=("f",)), "f": a_node(owner=AWAY)}, "c", "blocked",
                 id="a blocker of another project counts as a local one (brd test_project_scope.py:351)"),
    pytest.param(STORY, "d", "todo", id="a story whose children all release (brd test_core.py:700)"),
    pytest.param({**STORY, "s5": a_node(parent_id="s")}, "d", "blocked", id="a story with one todo child (brd test_core.py:707)"),
    pytest.param({"s": a_node(), "s1": a_node("done", "s"), "s2": a_node("in_progress", "s"), "d": a_node(blocked_by=("s",))},
                 "d", "blocked", id="a story with an in_progress child (brd test_core.py:714)"),
    pytest.param({"s": a_node(), "s1": a_node("done", "s"), "s2": a_node(parent_id="s", blocked_by=("i",)), "i": an_issue("open"),
                  "d": a_node(blocked_by=("s",))}, "d", "blocked", id="a story with a blocked child (brd test_core.py:721)"),
    pytest.param(MILESTONE, "d", "blocked", id="a milestone with an unfinished story (brd test_core.py:735)"),
    pytest.param({**MILESTONE, "s2b": a_node("done", "s2")}, "d", "todo",
                 id="the same milestone once it finishes (brd test_core.py:747)"),
    pytest.param({"m": a_node(), "s1": a_node("done", "m"), "s1a": a_node(parent_id="s1"), "s2": a_node(parent_id="m"),
                  "s2a": a_node("done", "s2"), "d": a_node(blocked_by=("m",))}, "d", "todo",
                 id="a done story with a todo child releases its milestone (brd test_core.py:751)"),
    pytest.param({"s": a_node(), "s1": a_node("done", "s"), "s2": a_node("done", "s")}, "s", "todo",
                 id="a container keeps its own status (brd test_core.py:763)"),
    pytest.param({"b": a_node(), "d": a_node(blocked_by=("b",))}, "d", "blocked",
                 id="a childless todo blocker blocks (brd test_core.py:770)"),
    pytest.param({"s": a_node("in_progress"), "s1": a_node("done", "s"), "d": a_node(blocked_by=("s",))}, "d", "todo",
                 id="an in_progress container with done children releases (brd test_core.py:777)"),
    pytest.param(HELD_CONTAINER, "d", "todo", id="a blocked container with done children releases (brd test_core.py:784)"),
    pytest.param(HELD_CONTAINER, "s", "blocked", id="that container itself reads blocked (brd test_core.py:790)"),
    pytest.param({"s": a_node("done"), "s1": a_node(parent_id="s"), "d": a_node(blocked_by=("s",))}, "d", "todo",
                 id="a done container with a todo child releases (brd test_core.py:794)"),
    pytest.param({"s": a_node(), "s1": a_node("done", "s"), "s2": a_node(parent_id="s", blocked_by=("s",))}, "s2", "blocked",
                 id="a child blocked by its own container ends blocked (brd test_core.py:801)"),
    pytest.param(DEPENDENT_CHILD, "a", "blocked", id="a container's dependent blocking its child (brd test_core.py:808)"),
    pytest.param(DEPENDENT_CHILD, "s1", "blocked", id="the container's child blocked by that dependent (brd test_core.py:808)"),
    pytest.param(PARENT_CYCLE, "d", "blocked", id="a stored parent cycle ends (brd test_core.py:832)"),
    pytest.param(PARENT_CYCLE, "p", "todo", id="a card of a stored parent cycle with no blockers keeps todo"),
    pytest.param({"s": a_node(owner=AWAY), "s1": a_node("done", "s", owner=AWAY), "s2": a_node("canceled", "s", owner=AWAY),
                  "c": a_node(blocked_by=("s",))}, "c", "todo",
                 id="a container of another project releases when its children do (brd test_project_scope.py:374)"),
    pytest.param(CHAIN, "n0", "blocked", id="a chain of a hundred blockers resolves to its end"),
])
def test_resolve_status(graph, card_id, then):
    assert resolve_status(card_id, graph, child_index(graph)) == then


@pytest.mark.parametrize("graph, card_id, then", [
    *[pytest.param({"c": a_node(status)}, "c", True, id=f"a {status} card is released") for status in RELEASING],
    pytest.param({"c": a_node("in_progress")}, "c", False, id="a childless in_progress card is not"),
    pytest.param({"c": a_node()}, "c", False, id="a childless todo card is not"),
    pytest.param({"c": a_node(), "k1": a_node("done", "c"), "k2": a_node("done", "c")}, "c", True,
                 id="a todo card whose children are all done is"),
    pytest.param({"c": a_node(), "k1": a_node("done", "c"), "k2": a_node("in_progress", "c")}, "c", False,
                 id="one in_progress child holds it"),
    pytest.param({"c": a_node("in_progress"), "k1": a_node("merged", "c")}, "c", True,
                 id="an in_progress card whose children are all released is"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(), "k1": a_node("done", "c")}, "c", True,
                 id="a held-back todo card whose children are all done is"),
    pytest.param(CYCLE, "a", False, id="a card of a stored blocking cycle is not"),
    pytest.param(PARENT_CYCLE, "p", False, id="a card of a stored parent cycle is not"),
])
def test_is_released(graph, card_id, then):
    assert is_released(card_id, graph, child_index(graph)) is then


@pytest.mark.parametrize("graph, then", [
    pytest.param({}, {}, id="an empty graph has no children"),
    pytest.param({"p": a_node(), "a": a_node(parent_id="p"), "b": a_node(parent_id="p"), "c": a_node(parent_id="a")},
                 {"p": ["a", "b"], "a": ["c"]}, id="each parent lists its children in the order of the graph"),
    pytest.param({"i": an_issue("open", "I"), "k": a_node(parent_id="i"), "d": a_document("Doc")}, {"i": ["k"]},
                 id="only cards are children"),
])
def test_child_index(graph, then):
    assert child_index(graph) == then
