import pytest

from tests.modules.runs.builders import a_card, a_milestone_root
from unlit.modules.runs.application.logic.milestone_is_open import is_closed_unlanded, milestone_is_open, open_card_ids


@pytest.mark.parametrize("root, is_open", [
    pytest.param(a_milestone_root("a"), True, id="a todo root with an open child is open"),
    pytest.param(
        a_milestone_root("a", status="in_progress", children=[a_card("a1", "done", [a_card("a1x", "todo")])]),
        True,
        id="an in-progress root whose only open card is a grandchild is open",
    ),
    pytest.param(a_milestone_root("a", status="done"), False, id="a done root is not open"),
    pytest.param(a_milestone_root("a", status="Done"), False, id="a done root in any case is not open"),
    pytest.param(a_milestone_root("a", status="merged"), False, id="a merged root is not open"),
    pytest.param(a_milestone_root("a", status="MERGED"), False, id="a merged root in any case is not open"),
    pytest.param(a_milestone_root("a", status="canceled"), False, id="a canceled root with an open child is not open"),
    pytest.param(a_milestone_root("a", status="archived"), False, id="an archived root with an open child is not open"),
    pytest.param(
        a_milestone_root("a", children=[a_card("a1", "done"), a_card("a2", "merged")]),
        False,
        id="a todo root whose children are all finished is not open",
    ),
    pytest.param(
        a_milestone_root("a", children=[a_card("a1", "canceled", [a_card("a1x", "todo")])]),
        False,
        id="a root whose only open card sits under a canceled card is not open",
    ),
    pytest.param(a_milestone_root("a", children=[]), False, id="a todo root with no children is not open"),
])
def test_milestone_is_open(root, is_open):
    assert milestone_is_open(root) is is_open


@pytest.mark.parametrize("status, is_open", [
    pytest.param("in_progress", True, id="an in-progress root"),
    pytest.param("done", True, id="a done root"),
    pytest.param("Merged", False, id="a merged root in any case"),
    pytest.param("canceled", False, id="a canceled root"),
    pytest.param("ARCHIVED", False, id="an archived root in any case"),
])
def test_a_root_with_a_live_run_and_every_card_finished_is_open_unless_landed(status, is_open):
    root = a_milestone_root("a", status=status, children=[a_card("a1", "done", [a_card("a1x", "done")])])

    assert (milestone_is_open(root, {"a"}), milestone_is_open(root, {"b"})) == (is_open, False)


@pytest.mark.parametrize("status, child, closed", [
    pytest.param("done", "done", True, id="done with every card done"),
    pytest.param("done", "todo", True, id="done over an open card"),
    pytest.param("in_progress", "done", True, id="in progress with every card done"),
    pytest.param("in_progress", "todo", False, id="open"),
    pytest.param("in_progress", "canceled", False, id="nothing in play under it"),
    pytest.param("merged", "done", False, id="merged"),
    pytest.param("canceled", "done", False, id="canceled"),
    pytest.param("archived", "done", False, id="archived"),
])
def test_is_closed_unlanded(status, child, closed):
    assert is_closed_unlanded(a_milestone_root("a", status=status, children=[a_card("a1", child)])) is closed


def test_open_card_ids_lists_the_unfinished_cards_in_play_at_any_depth():
    root = a_milestone_root("a", children=[
        a_card("a1", "done", [a_card("a1x", "todo"), a_card("a1y", "merged")]),
        a_card("a2", "canceled", [a_card("a2x", "todo")]),
        a_card("a3", "in_progress", [a_card("a3x", "todo")]),
    ])

    assert open_card_ids(root) == ["a1x", "a3", "a3x"]
