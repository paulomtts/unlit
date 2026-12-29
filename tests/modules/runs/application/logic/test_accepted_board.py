from copy import deepcopy

import pytest

from tests.modules.runs.builders import a_card
from unlit.modules.runs.application.logic.accepted_board import JudgedStories, closed_again, judged_stories
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.domain.census import RecordedWork
from unlit.modules.runs.domain.published import CardNode


def after(card: CardNode, *blockers: str) -> CardNode:
    return card.model_copy(update={"blocked_by": list(blockers)})


def retitled(card: CardNode) -> CardNode:
    return card.model_copy(update={"title": f"new {card.title}"})


def a_board(*stories: CardNode) -> CardNode:
    return a_card("m", "in_progress", list(stories))


def chain(t1: str = "todo", t2: str = "todo") -> list[CardNode]:
    return [a_card("t1", t1), after(a_card("t2", t2), "t1")]


def board_b(t1: str = "todo", t2: str = "todo") -> CardNode:
    return a_board(a_card("s1", "todo", chain(t1, t2)), a_card("s2", "todo", [a_card("t3")]))


def a_recorded(branches: tuple[str, ...] = (), begun: tuple[str, ...] = ()) -> RecordedWork:
    return RecordedWork(
        branches={card: f"m/task-{card}" for card in branches},
        begun={card: f"m/task-{card}" for card in begun},
        kept=frozenset(),
        stories=frozenset(),
    )


S2 = a_card("s2", "todo", [a_card("t3")])


@pytest.mark.parametrize("accepted, now, recorded, touched, gained", [
    pytest.param(board_b(), board_b(), a_recorded(), set(), set(), id="the_same_board"),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", [*chain(), a_card("t4")]), S2), a_recorded(), {"s1"}, {"s1"},
        id="a_card_added_touches_its_story_and_it_gained",
    ),
    pytest.param(board_b(), board_b(t2="canceled"), a_recorded(), {"s1"}, set(), id="a_card_canceled_touches_its_story"),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", [after(a_card("t1"), "t2"), a_card("t2")]), S2), a_recorded(), {"s1"}, set(),
        id="two_cards_swapped_touch_their_story",
    ),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", [a_card("t1")]), a_card("s2", "todo", [a_card("t3"), a_card("t2")])),
        a_recorded(), {"s1", "s2"}, {"s2"},
        id="a_card_moved_touches_both_stories",
    ),
    pytest.param(board_b(), board_b(t1="done"), a_recorded(), {"s1"}, set(), id="a_card_set_done_by_hand_touches_its_story"),
    pytest.param(
        board_b(t1="done"), board_b(), a_recorded(), {"s1"}, {"s1"},
        id="a_card_an_earlier_run_finished_set_back_touches_and_gains",
    ),
    pytest.param(
        board_b(), board_b(t1="done"), a_recorded(branches=("t1",)), set(), set(), id="a_card_this_run_built_touches_nothing",
    ),
    pytest.param(
        board_b(), board_b(), a_recorded(branches=("t1",)), set(), {"s1"}, id="a_card_this_run_built_set_back_to_todo_gains",
    ),
    pytest.param(
        board_b(), board_b(), a_recorded(begun=("t1",)), set(), {"s1"},
        id="a_built_card_planned_again_still_gains_at_the_next_plan",
    ),
    pytest.param(
        board_b(), board_b(t1="in_progress"), a_recorded(begun=("t1",)), set(), {"s1"}, id="a_card_this_run_began_touches_nothing",
    ),
    pytest.param(
        board_b(), a_board(retitled(a_card("s1", "todo", [retitled(a_card("t1")), after(a_card("t2"), "t1")])), S2),
        a_recorded(), set(), set(),
        id="a_retitled_card_touches_nothing",
    ),
    pytest.param(
        board_b(), a_board(S2, after(a_card("s1", "todo", chain()), "s2")), a_recorded(), set(), set(),
        id="a_story_edge_touches_nothing",
    ),
    pytest.param(
        board_b(), a_board(*board_b().children, a_card("s3", "todo", [a_card("t5")])), a_recorded(), {"s3"}, {"s3"},
        id="a_new_story_with_a_card",
    ),
    pytest.param(
        board_b(), a_board(*board_b().children, a_card("s3", "todo", [a_card("t5", "done")])), a_recorded(), {"s3"}, set(),
        id="a_new_story_with_none",
    ),
    pytest.param(
        board_b(t1="done"), a_board(a_card("s1", "todo", [*chain(t1="done"), a_card("t4", "done")]), S2),
        a_recorded(), {"s1"}, set(),
        id="an_open_card_from_the_start_is_not_gained",
    ),
    pytest.param(
        board_b(t1="Done"), board_b(t1="done"), a_recorded(), set(), set(), id="a_status_in_another_case_touches_nothing",
    ),
    pytest.param(
        board_b(t1="done"), board_b(t1="merged"), a_recorded(), set(), set(), id="a_card_merged_after_done_touches_nothing",
    ),
    pytest.param(board_b(t1="DONE"), board_b(t1="MERGED"), a_recorded(), set(), set(), id="merged_in_capitals_too"),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", chain())), a_recorded(), set(), set(), id="a_deleted_story_is_in_neither_set",
    ),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", chain()), a_card("s2", "canceled", [a_card("t3")])), a_recorded(), set(), set(),
        id="a_canceled_story_is_in_neither_set",
    ),
    pytest.param(a_board(), a_board(), a_recorded(), set(), set(), id="an_empty_board"),
])
def test_judged_stories_names_the_touched_and_gained_stories(accepted, now, recorded, touched, gained):
    result = judged_stories(flatten_milestone(accepted), flatten_milestone(now), recorded)

    assert result == JudgedStories(touched=frozenset(touched), gained=frozenset(gained))


def test_inputs_are_not_changed():
    accepted = flatten_milestone(board_b())
    now = flatten_milestone(a_board(a_card("s1", "todo", [a_card("t1")]), a_card("s2", "todo", [a_card("t3"), a_card("t2")])))
    recorded = a_recorded(branches=("t1",), begun=("t3",))
    accepted_before, now_before, recorded_before = deepcopy(accepted), deepcopy(now), deepcopy(recorded)

    judged_stories(accepted, now, recorded)

    assert accepted == accepted_before
    assert now == now_before
    assert recorded == recorded_before



def a_closing_tree(s1: str, t1: str = "done") -> CardNode:
    return a_board(a_card("s1", s1, [a_card("t1", t1)]), a_card("s2", "todo", [a_card("t3")]))


@pytest.mark.parametrize("planned, tree, accepted, gained, expected", [
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("done"), frozenset(), "done",
        id="a_done_story_that_gained_nothing_is_closed_again",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("done"), frozenset({"s1"}), "in_progress",
        id="one_that_gained_stays_as_planned",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("in_progress"), a_closing_tree("in_progress"), frozenset(), "in_progress",
        id="a_story_that_was_not_done_is_left",
    ),
    pytest.param(
        a_closing_tree("in_progress", "todo"), a_closing_tree("done", "todo"), a_closing_tree("in_progress", "todo"), frozenset(),
        "in_progress",
        id="a_story_the_re_roll_closed_whose_canceled_card_is_open_again_stays_open",
    ),
    pytest.param(
        a_closing_tree("in_progress", "todo"), a_closing_tree("done", "todo"), a_closing_tree("todo", "todo"), frozenset(),
        "in_progress",
        id="a_story_set_done_by_hand_during_the_run_with_an_open_card_stays_open",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_board(a_card("s2", "todo", [a_card("t3")])), frozenset(),
        "in_progress",
        id="a_story_the_start_did_not_hold_is_left",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("Done"), a_closing_tree("DONE"), frozenset(), "done",
        id="statuses_in_another_case_close_it_again",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("merged"), a_closing_tree("done"), frozenset(), "in_progress",
        id="a_story_merged_on_the_board_is_left",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("merged"), frozenset(), "in_progress",
        id="a_story_merged_at_the_start_is_left",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("done"), ["s1"], "in_progress",
        id="gained_as_a_list_keeps_it_open",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("done"), ["s2"], "done",
        id="a_list_naming_another_story_closes_it",
    ),
])
def test_closed_again_gives_done_back_to_a_story_that_gained_nothing(planned, tree, accepted, gained, expected):
    result = closed_again(planned, tree, accepted, gained)

    first, *rest = planned.children
    assert result == planned.model_copy(update={"children": [first.model_copy(update={"status": expected}), *rest]})


def nodes(root: CardNode) -> list[CardNode]:
    return [root, *(node for child in root.children for node in nodes(child))]


def test_the_given_tree_is_not_changed():
    planned = a_closing_tree("in_progress").model_copy(update={"blocked_by": ["m0"]})
    tree, accepted, gained = a_closing_tree("done"), a_closing_tree("done"), frozenset({"s9"})
    planned_before, tree_before, accepted_before = deepcopy(planned), deepcopy(tree), deepcopy(accepted)

    result = closed_again(planned, tree, accepted, gained)

    assert result.children[0].status == "done"
    assert planned == planned_before
    assert tree == tree_before
    assert accepted == accepted_before
    assert gained == frozenset({"s9"})
    assert all(
        mine is not theirs and mine.children is not theirs.children and mine.blocked_by is not theirs.blocked_by
        for mine, theirs in zip(nodes(result), nodes(planned), strict=True)
    )
