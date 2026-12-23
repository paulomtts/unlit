from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.reach import blockers_of, in_order


def _keys(cards):
    return tuple(card.key for card in cards)


def test_blockers_are_followed_through_other_cards():
    given = proposal(milestone(), story("s"), subtask("a", "s"), subtask("b", "s", blocked_by=("a",)),
                     subtask("c", "s", blocked_by=("b",)))

    assert blockers_of(given) == {
        "m": frozenset(), "s": frozenset(), "a": frozenset(), "b": frozenset({"a"}), "c": frozenset({"b", "a"}),
    }


def test_blockers_of_ends_on_a_cycle_and_keeps_a_key_that_names_no_card():
    given = proposal(milestone(), story("s"), subtask("a", "s", blocked_by=("b",)),
                     subtask("b", "s", blocked_by=("a", "ghost")))

    assert blockers_of(given) == {
        "m": frozenset(), "s": frozenset(), "a": frozenset({"a", "b", "ghost"}), "b": frozenset({"a", "b", "ghost"}),
    }


def test_in_order_puts_blockers_first_and_keeps_file_order_otherwise():
    given = proposal(milestone(), story("s"), subtask("t3", "s", blocked_by=("t2",)), subtask("t1", "s"),
                     subtask("t2", "s", blocked_by=("t1",)), subtask("x", "s"))

    assert _keys(in_order(given, given.children("s"))) == ("t1", "t2", "t3", "x")


def test_in_order_counts_a_blocker_reached_through_a_card_it_was_not_given():
    given = proposal(milestone(), story("c", blocked_by=("b",)), story("a"), story("b", blocked_by=("a",)))

    assert _keys(in_order(given, (given.cards[1], given.cards[2]))) == ("a", "c")


def test_in_order_puts_cards_on_a_cycle_last_in_file_order():
    given = proposal(milestone(), story("s"), subtask("p", "s", blocked_by=("q",)), subtask("q", "s", blocked_by=("p",)),
                     subtask("r", "s"))

    assert (_keys(in_order(given, given.children("s"))), in_order(given, ())) == (("r", "p", "q"), ())
