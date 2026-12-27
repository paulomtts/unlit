import pytest

from tests.modules.runs.builders import a_card, a_milestone_root
from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.published import CardNode


def node_ids(levels: list[list[CardNode]]) -> list[list[str]]:
    return [[node.id for node in level] for level in levels]


def test_independent_milestones_share_level_zero_in_input_order():
    assert node_ids(board_levels([a_milestone_root("y"), a_milestone_root("x")])) == [["y", "x"]]


def test_a_milestone_chain_is_one_milestone_per_level():
    roots = [a_milestone_root("a"), a_milestone_root("b", ["a"]), a_milestone_root("c", ["b"])]
    assert node_ids(board_levels(roots)) == [["a"], ["b"], ["c"]]


def test_board_levels_keeps_input_order_not_id_order_in_a_shared_level():
    roots = [a_milestone_root("a"), a_milestone_root("c", ["a"]), a_milestone_root("b", ["a"]), a_milestone_root("d", ["b", "c"])]
    assert node_ids(board_levels(roots)) == [["a"], ["c", "b"], ["d"]]


def test_an_external_blocker_is_ignored_by_board_levels():
    roots = [a_milestone_root("a", ["not-on-this-board"]), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["a"], ["b"]]


def test_a_duplicated_blocker_does_not_hold_a_milestone_back():
    roots = [a_milestone_root("a"), a_milestone_root("b", ["a", "a"])]
    assert node_ids(board_levels(roots)) == [["a"], ["b"]]


def test_board_levels_returns_the_same_objects_and_leaves_the_input_alone():
    roots = [a_milestone_root("a"), a_milestone_root("b", ["a"]), a_milestone_root("c", ["a"])]
    before = list(roots)
    levels = board_levels(roots)
    assert roots == before
    assert [id(node) for level in levels for node in level] == [id(r) for r in roots]


def test_board_levels_of_no_roots_is_empty():
    assert board_levels([]) == []


def test_a_two_milestone_cycle_stops_board_levels_naming_both():
    roots = [a_milestone_root("a", ["b"]), a_milestone_root("b", ["a"])]
    with pytest.raises(DependencyCycleError, match="dependency cycle among milestones #a, #b"):
        board_levels(roots)


def test_board_levels_names_only_the_unplaced_milestones_of_a_cycle():
    roots = [a_milestone_root("root"), a_milestone_root("a", ["root", "b"]), a_milestone_root("b", ["a"])]
    with pytest.raises(DependencyCycleError) as caught:
        board_levels(roots)
    message = str(caught.value)
    assert "#a, #b" in message
    assert "#root" not in message


def test_a_self_blocking_milestone_stops_board_levels():
    with pytest.raises(DependencyCycleError, match="milestones #a"):
        board_levels([a_milestone_root("a", ["a"])])


def test_a_done_milestone_is_dropped_and_what_it_blocked_moves_to_level_zero():
    roots = [a_milestone_root("a", status="done"), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["b"]]


def test_an_open_milestone_with_only_done_descendants_is_dropped():
    roots = [
        a_milestone_root("a", children=[a_card("a1", "done", [a_card("a1x", "done")]), a_card("a2", "done")]),
        a_milestone_root("b", ["a"]),
    ]
    assert node_ids(board_levels(roots)) == [["b"]]


def test_an_open_milestone_with_no_children_is_dropped():
    roots = [a_milestone_root("a", children=[]), a_milestone_root("b")]
    assert node_ids(board_levels(roots)) == [["b"]]


def test_board_levels_keeps_a_root_whose_only_open_work_is_a_grandchild():
    roots = [a_milestone_root("a", children=[a_card("a1", "done", [a_card("a1x", "todo")])])]
    assert node_ids(board_levels(roots)) == [["a"]]


def test_board_levels_reads_done_case_insensitively():
    roots = [
        a_milestone_root("a", status="DONE"),
        a_milestone_root("b", children=[a_card("b1", "Done")]),
        a_milestone_root("c", ["a", "b"]),
    ]
    assert node_ids(board_levels(roots)) == [["c"]]


def test_board_levels_of_only_finished_milestones_is_empty():
    roots = [a_milestone_root("a", status="done"), a_milestone_root("b", children=[])]
    assert board_levels(roots) == []


def test_a_cycle_through_a_done_milestone_does_not_stop_board_levels():
    roots = [a_milestone_root("a", ["b"], status="done"), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["b"]]


@pytest.mark.parametrize("status", [
    pytest.param("done", id="a done root and a done tree are dropped"),
    pytest.param("merged", id="a merged root and a merged tree are dropped"),
    pytest.param("MERGED", id="an upper-case merged root and tree are dropped"),
    pytest.param("Done", id="a mixed-case done root and tree are dropped"),
])
def test_board_levels_drops_a_finished_root_and_a_finished_tree(status):
    done_child = CardNode(id="k", title="s", status=status)
    assert board_levels([a_milestone_root("a", status=status)]) == []
    assert board_levels([a_milestone_root("a", children=[done_child])]) == []
    nested = CardNode(id="s", title="s", status="done", children=[done_child])
    assert board_levels([a_milestone_root("a", children=[nested])]) == []


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled cards are ignored"),
    pytest.param("archived", id="archived cards are ignored"),
    pytest.param("CANCELED", id="upper-case canceled cards are ignored"),
    pytest.param("Archived", id="mixed-case archived cards are ignored"),
])
def test_board_levels_ignores_out_of_play_cards(status):
    dead = CardNode(id="k", title="s", status=status)
    dead_subtree = CardNode(id="d", title="s", status=status, children=[CardNode(id="t", title="t", status="todo")])
    assert board_levels([a_milestone_root("a", status=status)]) == []
    assert board_levels([a_milestone_root("a", children=[dead, dead_subtree])]) == []
    roots = [a_milestone_root("a", status=status), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["b"]]


@pytest.mark.parametrize("status", [
    pytest.param("done", id="a done milestone releases what it blocked"),
    pytest.param("merged", id="a merged milestone releases what it blocked"),
    pytest.param("MERGED", id="an upper-case merged milestone releases what it blocked"),
    pytest.param("Done", id="a mixed-case done milestone releases what it blocked"),
])
def test_board_levels_blocker_released_by_a_finished_milestone(status):
    roots = [a_milestone_root("a", status=status), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["b"]]


def test_board_levels_keeps_exactly_the_milestones_milestone_is_open_keeps():
    roots = [
        a_milestone_root("a"),
        a_milestone_root("b", status="done"),
        a_milestone_root("c", status="merged"),
        a_milestone_root("d", status="canceled"),
        a_milestone_root("e", children=[a_card("e1", "done")]),
        a_milestone_root("f", children=[a_card("f1", "canceled", [a_card("f1x", "todo")])]),
        a_milestone_root("g", ["a"]),
    ]
    kept = [node.id for level in board_levels(roots) for node in level]
    assert kept == [root.id for root in roots if milestone_is_open(root)]


def test_a_milestone_cycle_message_is_exact():
    with pytest.raises(DependencyCycleError) as caught:
        board_levels([a_milestone_root("a", ["b"]), a_milestone_root("b", ["a"])])
    assert str(caught.value) == "dag: dependency cycle among milestones #a, #b"


def test_a_finished_milestone_named_also_open_is_placed_and_holds_its_dependent_back():
    roots = [a_milestone_root("a", status="done", children=[a_card("a1", "done")]), a_milestone_root("b", ["a"])]

    assert (node_ids(board_levels(roots, also_open={"a"})), node_ids(board_levels(roots))) == ([["a"], ["b"]], [["b"]])
