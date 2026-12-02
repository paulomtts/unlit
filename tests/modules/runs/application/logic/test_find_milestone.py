import pytest

from tests.modules.runs.builders import a_card_node, a_milestone_tree, an_id
from unlit.modules.runs.application.logic.find_milestone import find_milestone
from unlit.modules.runs.domain.errors import MilestoneNotFoundError


def test_matches_a_root_card_by_exact_id():
    assert find_milestone([a_milestone_tree()], an_id(1)).title == "Milestone 12: CSV export"


def test_matches_by_case_insensitive_title_substring():
    assert find_milestone([a_milestone_tree()], "csv export").id == an_id(1)


def test_fails_loudly_when_nothing_matches():
    with pytest.raises(MilestoneNotFoundError, match="no milestone card"):
        find_milestone([a_milestone_tree()], "nonexistent")


def test_fails_loudly_on_ambiguity_rather_than_guessing():
    other = a_card_node(9, "Milestone 13: CSV import")
    with pytest.raises(MilestoneNotFoundError, match="ambiguous"):
        find_milestone([a_milestone_tree(), other], "csv")


def test_exact_title_match_wins_outright_over_a_longer_title_containing_it():
    longer = a_card_node(9, "Milestone 12: CSV export, revisited")
    tree = a_milestone_tree()
    assert find_milestone([longer, tree], "Milestone 12: CSV export").id == an_id(1)
    assert find_milestone([longer, tree], "milestone 12: csv export").id == an_id(1)


def test_zero_match_message_lists_every_root_title():
    other = a_card_node(9, "Milestone 13: CSV import")
    with pytest.raises(MilestoneNotFoundError) as caught:
        find_milestone([a_milestone_tree(), other], "nonexistent")
    assert str(caught.value) == (
        'no milestone card matching "nonexistent" — root cards are: '
        "Milestone 12: CSV export, Milestone 13: CSV import"
    )


def test_zero_match_message_says_none_when_there_are_no_roots():
    with pytest.raises(MilestoneNotFoundError) as caught:
        find_milestone([], "anything")
    assert str(caught.value) == 'no milestone card matching "anything" — root cards are: (none)'


def test_two_match_message_lists_both_matching_titles():
    other = a_card_node(9, "Milestone 13: CSV import")
    with pytest.raises(MilestoneNotFoundError) as caught:
        find_milestone([a_milestone_tree(), other], "csv")
    assert str(caught.value) == (
        'ambiguous milestone "csv" — matches: '
        "Milestone 12: CSV export, Milestone 13: CSV import"
    )


def test_needle_is_stripped_before_matching():
    assert find_milestone([a_milestone_tree()], "  csv export  ").id == an_id(1)
    assert find_milestone([a_milestone_tree()], f" {an_id(1)}\n").id == an_id(1)


def test_none_roots_is_treated_as_empty():
    with pytest.raises(MilestoneNotFoundError) as caught:
        find_milestone(None, "anything")
    assert str(caught.value).endswith("root cards are: (none)")


def test_exact_title_returns_first_of_duplicate_titles():
    first = a_card_node(7, "Milestone 3")
    second = a_card_node(8, "Milestone 3")
    assert find_milestone([first, second], "milestone 3").id == an_id(7)


def test_numeric_needle_does_not_resolve_via_a_longer_digit_run():
    with pytest.raises(MilestoneNotFoundError, match="no milestone card"):
        find_milestone([a_milestone_tree()], 2)
    with pytest.raises(MilestoneNotFoundError, match="no milestone card"):
        find_milestone([a_milestone_tree()], "2")


def test_numeric_needle_resolves_a_card_whose_whole_digit_run_equals_it():
    twelve = a_card_node(9, "Milestone 12")
    assert find_milestone([twelve], 12).id == an_id(9)


def test_two_does_not_resolve_milestone_twelve():
    twelve = a_card_node(9, "Milestone 12")
    with pytest.raises(MilestoneNotFoundError) as caught:
        find_milestone([twelve], "2")
    assert str(caught.value) == 'no milestone card matching "2" — root cards are: Milestone 12'


def test_numeric_needle_rejects_run_extending_right():
    twenty_three = a_card_node(9, "Milestone 23: import")
    with pytest.raises(MilestoneNotFoundError, match="no milestone card"):
        find_milestone([twenty_three], "2")


def test_numeric_guard_inspects_only_the_first_hit():
    card = a_card_node(9, "Milestone 12, part 2")
    with pytest.raises(MilestoneNotFoundError, match="no milestone card"):
        find_milestone([card], "2")


def test_numeric_needle_still_picks_the_single_standalone_run():
    twelve = a_card_node(8, "Milestone 12: CSV export")
    two = a_card_node(9, "Milestone 2: JSON export")
    assert find_milestone([twelve, two], "2").id == an_id(9)


def test_non_numeric_needle_skips_the_digit_run_guard():
    assert find_milestone([a_milestone_tree()], "milestone 1").id == an_id(1)


def test_digit_run_guard_widens_over_ascii_digits_only():
    card = a_card_node(9, "Milestone ٢2")
    assert find_milestone([card], "2").id == an_id(9)
