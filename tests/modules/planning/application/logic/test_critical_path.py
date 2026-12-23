from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.critical_path import critical_path
from unlit.modules.planning.application.logic.story_lanes import lanes
from unlit.modules.planning.domain.published import PlanMetrics

_DIAMOND = proposal(
    milestone(), story("a"), story("b"), story("c", blocked_by=("a", "b")), story("d", blocked_by=("c",)),
    subtask("a1", "a"), subtask("a2", "a", blocked_by=("a1",)), subtask("a3", "a", blocked_by=("a2",)), subtask("b1", "b"),
    subtask("c1", "c"), subtask("c2", "c", blocked_by=("c1",)), subtask("d1", "d"),
)


def test_the_critical_path_is_the_chain_with_the_most_subtasks():
    given = _DIAMOND

    assert critical_path(given) == ("a1", "a2", "a3", "c1", "c2", "d1")
    assert PlanMetrics(critical_path=critical_path(given), lanes=lanes(given)) == PlanMetrics(
        critical_path=("a1", "a2", "a3", "c1", "c2", "d1"), lanes=("a", "b"))


def test_one_story_is_its_own_path():
    given = proposal(milestone(), story("s"), subtask("s1", "s"), subtask("s2", "s", blocked_by=("s1",)))

    assert critical_path(given) == ("s1", "s2")


def test_a_tie_keeps_the_first_chain_in_file_order():
    given = proposal(milestone(), story("y"), story("x"), story("z", blocked_by=("x", "y")),
                     subtask("y1", "y"), subtask("x1", "x"), subtask("z1", "z"))

    assert critical_path(given) == ("y1", "z1")


def test_subtasks_come_in_chain_order_whatever_the_file_order():
    given = proposal(milestone(), story("c", blocked_by=("a",)), story("a"), subtask("a2", "a", blocked_by=("a1",)),
                     subtask("a1", "a"), subtask("c1", "c"))

    assert critical_path(given) == ("a1", "a2", "c1")


def test_no_stories_is_an_empty_path():
    assert critical_path(proposal(milestone())) == ()
    assert critical_path(proposal()) == ()


def test_a_cycle_among_stories_still_returns():
    given = proposal(milestone(), story("a", blocked_by=("b",)), story("b", blocked_by=("a",)), story("c"),
                     subtask("a1", "a"), subtask("b1", "b"), subtask("c1", "c"))

    path = critical_path(given)

    assert isinstance(path, tuple)
    assert set(path) <= {"a1", "b1", "c1"}


def test_a_story_without_subtasks_adds_no_key_but_keeps_the_chain():
    given = proposal(milestone(), story("a"), story("e", blocked_by=("a",)), story("f", blocked_by=("e",)),
                     subtask("a1", "a"), subtask("f1", "f"))

    assert critical_path(given) == ("a1", "f1")


def test_a_tie_between_chains_keeps_the_one_ending_first_in_file_order():
    given = proposal(milestone(), story("q"), story("p"), subtask("p1", "p"), subtask("q1", "q"))

    assert critical_path(given) == ("q1",)
