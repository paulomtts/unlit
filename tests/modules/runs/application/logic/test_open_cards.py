from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask, a_resume_census
from unlit.modules.runs.application.logic.open_cards import open_cards
from unlit.modules.runs.domain.resume import OpenCard

PREFIX = "m3"
BASE = "main"


def test_the_open_cards_are_the_remaining_subtasks_and_every_open_merged_roots_resolver():
    assert open_cards(a_resume_census(), branch_prefix=PREFIX, base_branch=BASE) == [
        OpenCard(a_plan_id(12), "task"),
        OpenCard(a_plan_id(13), "task"),
        OpenCard(a_plan_id(21), "task"),
        OpenCard(a_plan_id(31), "task"),
        OpenCard(f"base-{a_plan_id(3)}", "integrate"),
    ]


def test_a_closed_merged_story_has_no_resolver_and_a_single_blocker_story_none():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    closed = a_plan_story(4, [a_plan_subtask(41, "done")], status="done", blocked_by=[a.id, b.id])
    single = a_plan_story(5, [a_plan_subtask(51)], blocked_by=[a.id])

    assert open_cards([a, b, closed, single], branch_prefix=PREFIX, base_branch=BASE) == [
        OpenCard(a_plan_id(11), "task"), OpenCard(a_plan_id(21), "task"), OpenCard(a_plan_id(51), "task"),
    ]


def test_an_open_merged_story_with_no_subtasks_still_lists_its_resolver():
    a = a_plan_story(1, [a_plan_subtask(11, "done")], status="done")
    b = a_plan_story(2, [a_plan_subtask(21, "done")], status="done")
    joined = a_plan_story(3, [], blocked_by=[a.id, b.id])

    assert open_cards([a, b, joined], branch_prefix=PREFIX, base_branch=BASE) == [
        OpenCard(f"base-{a_plan_id(3)}", "integrate"),
    ]
