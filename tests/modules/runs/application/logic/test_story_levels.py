import pytest

from tests.modules.runs.builders import a_diamond, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.story_levels import compute_integrate_levels, compute_levels, topological_levels
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import DependencyCycleError


def ids(levels: list[list[StoryPlan]]) -> list[list[str]]:
    return [[story.id for story in level] for level in levels]


def test_linear_chain_is_one_story_per_level():
    stories = [a_story_plan("a"), a_story_plan("b", ["a"]), a_story_plan("c", ["b"])]
    assert ids(compute_levels(stories)) == [["a"], ["b"], ["c"]]


def test_diamond_groups_the_two_middle_stories_in_input_order():
    assert ids(compute_levels(a_diamond())) == [["a"], ["b", "c"], ["d"]]


def test_diamond_keeps_census_order_not_id_order_in_a_shared_level():
    stories = [a_story_plan("a"), a_story_plan("c", ["a"]), a_story_plan("b", ["a"]), a_story_plan("d", ["b", "c"])]
    assert ids(compute_levels(stories)) == [["a"], ["c", "b"], ["d"]]


def test_independent_roots_share_level_zero_in_input_order():
    assert ids(compute_levels([a_story_plan("y"), a_story_plan("x")])) == [["y", "x"]]


def test_a_done_story_is_dropped_from_dispatch_but_kept_for_integrate():
    stories = [a_story_plan("a", status="done"), a_story_plan("b", ["a"])]
    assert ids(compute_levels(stories)) == [["b"]]
    assert ids(compute_integrate_levels(stories)) == [["a"], ["b"]]


def test_an_open_story_whose_subtasks_are_all_done_is_dropped_from_dispatch():
    stories = [
        a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "DONE")]),
        a_story_plan("b", ["a"]),
    ]
    assert ids(compute_levels(stories)) == [["b"]]
    assert ids(compute_integrate_levels(stories)) == [["a"], ["b"]]


def test_an_open_story_with_no_subtasks_is_dropped_from_dispatch():
    stories = [a_story_plan("a", subtasks=[]), a_story_plan("b")]
    assert ids(compute_levels(stories)) == [["b"]]


def test_blocked_by_a_finished_story_and_an_external_id_lands_in_level_zero():
    stories = [a_story_plan("a", status="done"), a_story_plan("b", ["a", "outside"])]
    assert ids(compute_levels(stories)) == [["b"]]


def test_an_external_blocker_is_ignored_by_the_level_engine():
    stories = [a_story_plan("a", ["not-in-this-milestone"]), a_story_plan("b", ["a"])]
    assert ids(topological_levels(stories)) == [["a"], ["b"]]


def test_levels_return_the_same_objects_and_leave_the_input_list_alone():
    stories = a_diamond()
    before = list(stories)
    levels = topological_levels(stories)
    assert stories == before
    assert [id(story) for level in levels for story in level] == [id(s) for s in stories]


def test_empty_input_has_no_levels():
    assert topological_levels([]) == []
    assert compute_levels([]) == []
    assert compute_integrate_levels([]) == []


def test_a_two_story_cycle_stops_the_level_engine_naming_both():
    stories = [a_story_plan("a", ["b"]), a_story_plan("b", ["a"])]
    with pytest.raises(DependencyCycleError, match="dependency cycle among stories #a, #b"):
        topological_levels(stories)


def test_the_level_engine_lists_a_cycle_in_input_order_not_id_order():
    stories = [a_story_plan("b", ["a"]), a_story_plan("a", ["b"])]
    with pytest.raises(DependencyCycleError, match="dependency cycle among stories #b, #a"):
        topological_levels(stories)


def test_the_level_engine_names_only_the_unplaced_stories_of_a_cycle():
    stories = [a_story_plan("root"), a_story_plan("a", ["root", "b"]), a_story_plan("b", ["a"])]
    with pytest.raises(DependencyCycleError) as caught:
        compute_integrate_levels(stories)
    message = str(caught.value)
    assert "#a, #b" in message
    assert "#root" not in message


def test_a_self_blocking_story_stops_the_level_engine():
    with pytest.raises(DependencyCycleError, match="#a"):
        topological_levels([a_story_plan("a", ["a"])])


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="a canceled story is never dispatched"),
    pytest.param("archived", id="an archived story is never dispatched"),
    pytest.param("CANCELED", id="an upper-case canceled story is never dispatched"),
    pytest.param("Archived", id="a mixed-case archived story is never dispatched"),
])
def test_an_out_of_play_story_is_never_dispatched(status):
    stories = [a_story_plan("a", status=status), a_story_plan("b")]
    assert [[s.id for s in lvl] for lvl in compute_levels(stories)] == [["b"]]


@pytest.mark.parametrize("status", [
    pytest.param("done", id="a story blocked by a done story lands in level zero"),
    pytest.param("merged", id="a story blocked by a merged story lands in level zero"),
    pytest.param("MERGED", id="a story blocked by an upper-case merged story lands in level zero"),
    pytest.param("Done", id="a story blocked by a mixed-case done story lands in level zero"),
])
def test_a_story_blocked_by_a_finished_story_lands_in_level_zero(status):
    stories = [a_story_plan("a", status=status), a_story_plan("b", ["a"])]
    assert [[s.id for s in lvl] for lvl in compute_levels(stories)] == [["b"]]


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="a blocker on a canceled story is ignored"),
    pytest.param("archived", id="a blocker on an archived story is ignored"),
    pytest.param("CANCELED", id="a blocker on an upper-case canceled story is ignored"),
    pytest.param("Archived", id="a blocker on a mixed-case archived story is ignored"),
])
def test_a_blocker_on_an_out_of_play_story_is_ignored(status):
    stories = [a_story_plan("a", status=status), a_story_plan("b", ["a"]), a_story_plan("c")]
    assert [[s.id for s in lvl] for lvl in compute_levels(stories)] == [["b", "c"]]


def test_a_duplicated_blocker_does_not_hold_a_story_back():
    assert ids(topological_levels([a_story_plan("a"), a_story_plan("b", ["a", "a"])])) == [["a"], ["b"]]


def test_a_level_cycle_message_is_exact():
    with pytest.raises(DependencyCycleError) as caught:
        topological_levels([a_story_plan("a", ["b"]), a_story_plan("b", ["a"])])
    assert str(caught.value) == "dag: dependency cycle among stories #a, #b"
