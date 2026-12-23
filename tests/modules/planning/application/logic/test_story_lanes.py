from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.critical_path import critical_path
from unlit.modules.planning.application.logic.story_lanes import lanes, story_levels
from unlit.modules.planning.domain.published import PlanMetrics

_DIAMOND = proposal(
    milestone(), story("a"), story("b"), story("c", blocked_by=("a", "b")), story("d", blocked_by=("c",)),
    subtask("a1", "a"), subtask("a2", "a", blocked_by=("a1",)), subtask("a3", "a", blocked_by=("a2",)), subtask("b1", "b"),
    subtask("c1", "c"), subtask("c2", "c", blocked_by=("c1",)), subtask("d1", "d"),
)


def test_levels_place_a_story_after_all_its_blockers():
    assert story_levels(_DIAMOND) == (("a", "b"), ("c",), ("d",))


def test_the_lanes_are_the_widest_level():
    given = _DIAMOND

    assert lanes(given) == ("a", "b")
    assert PlanMetrics(critical_path=critical_path(given), lanes=lanes(given)) == PlanMetrics(
        critical_path=("a1", "a2", "a3", "c1", "c2", "d1"), lanes=("a", "b"))


def test_unrelated_stories_are_one_level():
    given = proposal(milestone(), story("a"), story("b"), story("c"), subtask("a1", "a"), subtask("b1", "b"),
                     subtask("c1", "c"))

    assert story_levels(given) == (("a", "b", "c"),)
    assert lanes(given) == ("a", "b", "c")


def test_no_stories_is_no_level_and_no_lane():
    assert story_levels(proposal(milestone())) == ()
    assert lanes(proposal(milestone())) == ()
    assert story_levels(proposal()) == ()
    assert lanes(proposal()) == ()


def test_a_tie_keeps_the_first_widest_level():
    given = proposal(milestone(), story("a"), story("b"), story("c", blocked_by=("a",)), story("d", blocked_by=("a",)),
                     subtask("a1", "a"), subtask("b1", "b"), subtask("c1", "c"), subtask("d1", "d"))

    assert story_levels(given) == (("a", "b"), ("c", "d"))
    assert lanes(given) == ("a", "b")


def test_stories_in_a_cycle_form_the_last_level():
    given = proposal(milestone(), story("a", blocked_by=("b",)), story("b", blocked_by=("a",)), story("c"),
                     subtask("a1", "a"), subtask("b1", "b"), subtask("c1", "c"))

    assert story_levels(given) == (("c",), ("a", "b"))
    assert lanes(given) == ("a", "b")


def test_a_blocker_that_is_not_a_story_is_ignored():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a1", "nope")), subtask("a1", "a"),
                     subtask("b1", "b"))

    assert story_levels(given) == (("a", "b"),)
