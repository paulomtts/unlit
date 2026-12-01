import pytest

from tests.modules.runs.builders import a_card_node, an_id
from unlit.modules.runs.application.logic.order_siblings import order_siblings
from unlit.modules.runs.domain.errors import CensusOrderError
from unlit.modules.runs.domain.published import CardNode


def titles(cards: list[CardNode]) -> list[str]:
    return [card.title for card in cards]


def test_chain_runs_in_dependency_order_not_creation_order():
    b = a_card_node(2, "b", created_at="2026-01-01T00:00:00Z", blocked_by=[an_id(1)])
    a = a_card_node(1, "a", created_at="2026-01-02T00:00:00Z")
    assert titles(order_siblings([b, a])) == ["a", "b"]


def test_independent_siblings_keep_creation_order():
    a = a_card_node(1, "a", created_at="2026-01-02T00:00:00Z")
    b = a_card_node(2, "b", created_at="2026-01-01T00:00:00Z")
    assert titles(order_siblings([a, b])) == ["b", "a"]


def test_three_card_chain_resolves_fully():
    c = a_card_node(3, "c", created_at="2026-01-01T00:00:00Z", blocked_by=[an_id(2)])
    b = a_card_node(2, "b", created_at="2026-01-02T00:00:00Z", blocked_by=[an_id(1)])
    a = a_card_node(1, "a", created_at="2026-01-03T00:00:00Z")
    assert titles(order_siblings([c, b, a])) == ["a", "b", "c"]


def test_edge_outside_sibling_set_does_not_order_siblings():
    a = a_card_node(1, "a", created_at="2026-01-01T00:00:00Z", blocked_by=[an_id(9)])
    b = a_card_node(2, "b", created_at="2026-01-02T00:00:00Z")
    assert titles(order_siblings([a, b])) == ["a", "b"]


@pytest.mark.parametrize("cards", [
    pytest.param([], id="no siblings give an empty list"),
    pytest.param(None, id="none gives an empty list"),
])
def test_empty_and_none_give_empty_list(cards):
    assert order_siblings(cards) == []


def test_cycle_raises_could_not_be_ordered():
    a = a_card_node(1, "a", created_at="2026-01-01T00:00:00Z", blocked_by=[an_id(2)])
    b = a_card_node(2, "b", created_at="2026-01-02T00:00:00Z", blocked_by=[an_id(1)])
    with pytest.raises(CensusOrderError, match="could not be ordered") as caught:
        order_siblings([a, b])
    assert isinstance(caught.value, ValueError)


def test_returns_the_same_card_objects_and_leaves_the_input_alone():
    b = a_card_node(2, "b", created_at="2026-01-01T00:00:00Z", blocked_by=[an_id(1)])
    a = a_card_node(1, "a", created_at="2026-01-02T00:00:00Z")
    given = [b, a]
    ordered = order_siblings(given)
    assert ordered[0] is a
    assert ordered[1] is b
    assert given == [b, a]
    assert given[0] is b


def test_ready_queue_is_re_sorted_after_every_pop():
    a = a_card_node(1, "a", created_at="2026-01-01T00:00:00Z")
    b = a_card_node(2, "b", created_at="2026-01-02T00:00:00Z", blocked_by=[an_id(1)])
    c = a_card_node(3, "c", created_at="2026-01-04T00:00:00Z")
    assert titles(order_siblings([c, b, a])) == ["a", "b", "c"]


def test_missing_created_at_sorts_first_and_ties_break_on_id():
    dated = a_card_node(1, "dated", created_at="2026-01-05T00:00:00Z")
    undated = a_card_node(2, "undated", created_at=None)
    assert titles(order_siblings([dated, undated])) == ["undated", "dated"]

    same = "2026-01-03T00:00:00Z"
    later_id = a_card_node(7, "seven", created_at=same)
    earlier_id = a_card_node(4, "four", created_at=same)
    assert titles(order_siblings([later_id, earlier_id])) == ["four", "seven"]


def test_self_block_is_a_cycle():
    a = a_card_node(1, "a", blocked_by=[an_id(1)])
    with pytest.raises(CensusOrderError) as caught:
        order_siblings([a])
    assert str(caught.value) == (
        "census: 1 card(s) could not be ordered — "
        f"cyclic blocked_by among siblings: {an_id(1)}"
    )


def test_duplicate_blocker_id_still_orders():
    b = a_card_node(2, "b", created_at="2026-01-01T00:00:00Z", blocked_by=[an_id(1), an_id(1)])
    a = a_card_node(1, "a", created_at="2026-01-02T00:00:00Z")
    assert titles(order_siblings([b, a])) == ["a", "b"]


def test_cycle_message_names_only_stuck_ids_in_input_order():
    free = a_card_node(3, "free", created_at="2026-01-01T00:00:00Z")
    b = a_card_node(2, "b", created_at="2026-01-02T00:00:00Z", blocked_by=[an_id(1)])
    a = a_card_node(1, "a", created_at="2026-01-03T00:00:00Z", blocked_by=[an_id(2)])
    with pytest.raises(CensusOrderError) as caught:
        order_siblings([b, free, a])
    assert str(caught.value) == (
        "census: 2 card(s) could not be ordered — "
        f"cyclic blocked_by among siblings: {an_id(2)}, {an_id(1)}"
    )
