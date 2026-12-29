from collections.abc import Iterable
from copy import deepcopy
from dataclasses import replace

import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.stack_links import before_finished, links_to_check
from unlit.modules.runs.domain.census import Census, RecordedWork, StackLink, StoryPlan, SubtaskPlan


def done(n: int) -> SubtaskPlan:
    return a_plan_subtask(n, "done")


def todo(n: int) -> SubtaskPlan:
    return a_plan_subtask(n, "todo")


def story(n: int, *subtasks: SubtaskPlan) -> StoryPlan:
    return a_plan_story(n, list(subtasks), "in_progress")


def a_census(*stories: StoryPlan) -> Census:
    return Census(milestone_title="milestone 1", stories=list(stories))


def recorded(built: Iterable[int] = (), stories: Iterable[int] = (), kept: Iterable[int] = ()) -> RecordedWork:
    return RecordedWork(
        branches={a_plan_id(n): f"m1/task-{n}" for n in built},
        kept=frozenset(a_plan_id(n) for n in kept),
        stories=frozenset(a_plan_id(n) for n in stories),
    )


def link(card: SubtaskPlan, before: Iterable[SubtaskPlan], needed: bool) -> StackLink:
    return StackLink(card=card, before=tuple(before), needed=needed)


def upper_done_with_branch(n: int) -> SubtaskPlan:
    return replace(a_plan_subtask(n, "DONE"), branch=f"m0/task-old-{n}")


@pytest.mark.parametrize("census, work, expected", [
    pytest.param(
        a_census(story(1, done(11), done(12), todo(13))),
        recorded(built=(11, 12), stories=(1,)),
        [],
        id="every_finished_card_was_built_by_this_run",
    ),
    pytest.param(
        a_census(story(1, done(11), todo(12))),
        recorded(),
        [link(done(11), (), True)],
        id="a_finished_card_before_an_open_one_is_needed",
    ),
    pytest.param(
        a_census(story(1, done(11), done(12))),
        recorded(built=(11,), stories=(1,)),
        [link(done(12), (done(11),), True)],
        id="the_last_card_of_a_story_the_run_has_a_row_for_is_needed",
    ),
    pytest.param(
        a_census(story(1, done(11), done(12))),
        recorded(),
        [link(done(11), (), False), link(done(12), (done(11),), False)],
        id="the_last_card_of_a_story_the_run_has_no_row_for_is_not_needed",
    ),
    pytest.param(
        a_census(story(1, a_plan_subtask(11, "merged"), todo(12))),
        recorded(),
        [link(a_plan_subtask(11, "merged"), (), True)],
        id="a_first_card_has_none_before_it",
    ),
    pytest.param(
        a_census(story(1, done(11), done(12), done(13), todo(14))),
        recorded(built=(11, 13), stories=(1,)),
        [link(done(12), (done(11),), False)],
        id="a_finished_card_between_two_finished_ones_is_looked_up_and_not_needed",
    ),
    pytest.param(
        a_census(story(1, done(11), todo(12), upper_done_with_branch(13), todo(14)), story(2, done(21), todo(22))),
        recorded(built=(11, 21)),
        [link(upper_done_with_branch(13), (todo(12), done(11)), True)],
        id="the_cards_before_are_nearest_first",
    ),
    pytest.param(
        a_census(story(2, done(21)), story(1, done(11), todo(12))),
        recorded(stories=(2,)),
        [link(done(21), (), True), link(done(11), (), True)],
        id="two_stories_keep_their_order",
    ),
    pytest.param(
        a_census(story(1, done(11), done(12))),
        recorded(built=(99,), stories=(9,), kept=(11,)),
        [link(done(11), (), False), link(done(12), (done(11),), False)],
        id="ids_the_census_does_not_hold_are_ignored",
    ),
    pytest.param(
        a_census(story(1, done(11), a_plan_subtask(12, "blocked"))),
        recorded(),
        [link(done(11), (), True)],
        id="a_next_card_in_another_status_is_not_finished",
    ),
    pytest.param(
        a_census(),
        recorded(built=(11,), stories=(1,)),
        [],
        id="a_census_with_no_stories",
    ),
    pytest.param(
        a_census(story(1)),
        recorded(stories=(1,)),
        [],
        id="a_story_with_no_subtasks",
    ),
])
def test_links_to_check(census, work, expected):
    before = deepcopy((census, work))

    result = links_to_check(census, work)

    assert result == expected
    assert (census, work) == before


def waiting(open_card: int, finished: int) -> str:
    return (
        f"card {a_plan_id(open_card)} is open and stands before card {a_plan_id(finished)}, which is already finished; "
        "move it after the finished cards"
    )


@pytest.mark.parametrize("census, expected", [
    pytest.param(a_census(story(1, done(11), todo(12)), story(2, todo(21))), [], id="open_cards_last"),
    pytest.param(
        a_census(story(1, todo(11), todo(12), done(13), done(14)), story(2, done(21), todo(22), a_plan_subtask(23, "Merged"))),
        [waiting(11, 13), waiting(12, 13), waiting(22, 23)],
        id="each_open_card_is_named_with_the_first_finished_one_after_it",
    ),
    pytest.param(a_census(a_plan_story(1, [todo(11), done(12)], "merged")), [], id="a_finished_story_is_not_judged"),
])
def test_before_finished_names_open_cards_before_finished_ones(census, expected):
    assert before_finished(census) == expected
