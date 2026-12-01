import pytest

from tests.modules.runs.builders import a_diamond, a_story_plan
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.domain.errors import DependencyCycleError


def test_a_two_story_cycle_is_reported_as_a_trail_from_the_first_story_walked():
    stories = [a_story_plan("a", ["b"]), a_story_plan("b", ["a"])]
    with pytest.raises(DependencyCycleError) as caught:
        assert_no_blocker_cycles(stories)
    assert "dependency cycle among stories #a -> #b -> #a" in str(caught.value)


def test_the_cycle_trail_follows_input_order_for_where_it_starts():
    stories = [a_story_plan("b", ["a"]), a_story_plan("a", ["b"])]
    with pytest.raises(DependencyCycleError, match="#b -> #a -> #b"):
        assert_no_blocker_cycles(stories)


def test_the_cycle_trail_omits_a_non_cyclic_story_that_led_into_it():
    stories = [a_story_plan("c", ["a"]), a_story_plan("a", ["b"]), a_story_plan("b", ["a"])]
    with pytest.raises(DependencyCycleError) as caught:
        assert_no_blocker_cycles(stories)
    message = str(caught.value)
    assert "dependency cycle among stories #a -> #b -> #a" in message
    assert "#c" not in message


def test_a_self_blocking_story_is_a_one_story_cycle():
    with pytest.raises(DependencyCycleError, match="#a -> #a"):
        assert_no_blocker_cycles([a_story_plan("a", ["a"])])


def test_a_cycle_between_finished_stories_is_still_caught():
    stories = [a_story_plan("a", ["b"], status="done"), a_story_plan("b", ["a"], status="done")]
    with pytest.raises(DependencyCycleError, match="#a -> #b -> #a"):
        assert_no_blocker_cycles(stories)


def test_an_external_blocker_does_not_trip_the_cycle_check():
    stories = [a_story_plan("a", ["not-in-this-milestone"]), a_story_plan("b", ["a"])]
    assert assert_no_blocker_cycles(stories) is None


def test_an_acyclic_milestone_passes_the_cycle_check():
    assert assert_no_blocker_cycles(a_diamond()) is None
    assert assert_no_blocker_cycles([]) is None


def test_a_three_story_cycle_is_reported_as_its_full_trail():
    stories = [a_story_plan("a", ["c"]), a_story_plan("b", ["a"]), a_story_plan("c", ["b"])]
    with pytest.raises(DependencyCycleError) as caught:
        assert_no_blocker_cycles(stories)
    assert str(caught.value) == "dag: dependency cycle among stories #a -> #c -> #b -> #a — no stack can be rooted until it is broken"
