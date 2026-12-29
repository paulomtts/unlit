import copy

from tests.modules.runs.builders import a_story_plan
from unlit.modules.runs.application.logic.carried_levels import carried_levels
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def planned(story_id: str, level: int, tip: str | None = None) -> PlannedStory:
    return PlannedStory(story=a_story_plan(story_id), level=level, bases={}, tip=f"m3/{story_id}" if tip is None else tip)


def test_no_earlier_round():
    a, b, c = planned("a", 0), planned("b", 0), planned("c", 1)

    assert carried_levels([], [[a, b], [c]]) == [[a, b], [c]]


def test_a_story_finished_in_the_first_round_is_still_listed():
    a, b = planned("a", 0), planned("b", 0)

    assert carried_levels([[a, b]], [[b]]) == [[b, a]]


def test_a_story_that_moved_to_another_level_is_listed_once_at_the_new_one():
    a, b_earlier, b_new = planned("a", 0), planned("b", 1), planned("b", 0, "m3/b-new")

    assert carried_levels([[a], [b_earlier]], [[b_new]]) == [[b_new, a]]


def test_a_story_added_later():
    a_earlier, a_latest, c = planned("a", 0), planned("a", 0, "m3/a-new"), planned("c", 1)

    assert carried_levels([[a_earlier]], [[a_latest], [c]]) == [[a_latest], [c]]


def test_a_story_that_left_the_plan_keeps_its_last_entry():
    a_earlier, a_latest, b = planned("a", 0), planned("a", 0, "m3/a-new"), planned("b", 1)

    assert carried_levels([[a_earlier], [b]], [[a_latest]]) == [[a_latest], [b]]


def test_an_emptied_level_between_two_others_is_not_listed():
    a, b_earlier, b_new, d = planned("a", 0), planned("b", 1), planned("b", 0, "m3/b-new"), planned("d", 2)

    assert carried_levels([[a], [b_earlier], [d]], [[b_new]]) == [[b_new, a], [d]]


def test_a_story_the_latest_plan_holds_twice_is_listed_once():
    first, second = planned("a", 0), planned("a", 1, "m3/a-new")

    assert carried_levels([], [[first], [second]]) == [[first]]


def test_inputs_are_not_changed():
    earlier = [[planned("a", 0)], [planned("b", 1)]]
    latest = [[planned("b", 0, "m3/b-new")], [planned("c", 1)]]
    snapshot = copy.deepcopy((earlier, latest))

    carried_levels(earlier, latest)

    assert (earlier, latest) == snapshot
