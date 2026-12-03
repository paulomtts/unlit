import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import DependencyCycleError

PREFIX = "m3"
BASE = "main"


def branch_of(subtask: SubtaskPlan) -> str:
    return subtask_branch(PREFIX, subtask)


def test_a_done_first_subtask_anchors_the_second_and_a_done_blocker_gives_its_tip():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status="done")
    b = a_plan_story(2, [a_plan_subtask(21, "done"), a_plan_subtask(22)], blocked_by=[a.id])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[b.id])

    levels = plan_levels([a, b, c], branch_prefix=PREFIX, base_branch=BASE)

    assert [[planned.story.id for planned in level] for level in levels] == [[b.id], [c.id]]
    b_plan, c_plan = levels[0][0], levels[1][0]
    assert (b_plan.level, c_plan.level) == (0, 1)
    assert b_plan.bases == {a_plan_id(21): branch_of(a.subtasks[-1]), a_plan_id(22): branch_of(b.subtasks[0])}
    assert b_plan.tip == branch_of(b.subtasks[-1])
    assert [subtask.id for subtask in remaining_subtasks(b_plan.story)] == [a_plan_id(22)]
    assert c_plan.bases == {a_plan_id(31): branch_of(b.subtasks[-1])}
    assert c_plan.tip == branch_of(c.subtasks[-1])


def test_a_two_blocker_story_roots_on_its_merged_base():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31), a_plan_subtask(32)], blocked_by=[b.id, "outside", a.id])

    levels = plan_levels([a, b, c], branch_prefix=PREFIX, base_branch=BASE)

    assert [[planned.story.id for planned in level] for level in levels] == [[a.id, b.id], [c.id]]
    c_plan = levels[1][0]
    assert c_plan.bases == {a_plan_id(31): "m3/base-00000003", a_plan_id(32): branch_of(c.subtasks[0])}
    assert c_plan.tip == branch_of(c.subtasks[-1])


def test_a_blocker_cycle_is_refused_before_any_geometry():
    a = a_plan_story(1, [a_plan_subtask(11)], blocked_by=[a_plan_id(2)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a_plan_id(1)])

    with pytest.raises(DependencyCycleError):
        plan_levels([a, b], branch_prefix=PREFIX, base_branch=BASE)


def test_a_story_behind_a_subtask_less_two_blocker_story_stacks_on_that_base():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    joined = a_plan_story(3, [], blocked_by=[a.id, b.id])
    d = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[joined.id])

    levels = plan_levels((a, b, joined, d), branch_prefix=PREFIX, base_branch=BASE)

    assert [[planned.story.id for planned in level] for level in levels] == [[a.id, b.id, d.id]]
    assert levels[0][2].bases == {a_plan_id(41): "m3/base-00000003"}


def test_a_milestone_with_nothing_pending_plans_no_levels():
    a = a_plan_story(1, [a_plan_subtask(11, "done")], status="done")

    assert plan_levels([a], branch_prefix=PREFIX, base_branch=BASE) == []
