from tests.modules.runs.builders import a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.domain.stack import RootPlan

PREFIX = "m3"
BASE = "main"


def test_every_census_story_is_rooted_and_tipped_done_ones_included():
    a = a_plan_story(1, [a_plan_subtask(11, "done")], status="done")
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a.id])
    levels = plan_levels([a, b], branch_prefix=PREFIX, base_branch=BASE)

    plan = supervisor_plan([a, b], levels, {}, branch_prefix=PREFIX, base_branch=BASE)

    assert plan.stories == (a, b)
    assert plan.levels == ((levels[0][0],),)
    assert plan.roots[a.id] == RootPlan("base", "main", ())
    assert plan.roots[b.id] == RootPlan("tip", subtask_branch(PREFIX, a.subtasks[-1]), (a.id,))
    assert plan.tips == {a.id: subtask_branch(PREFIX, a.subtasks[-1]), b.id: subtask_branch(PREFIX, b.subtasks[-1])}
    assert list(plan.planned) == [b.id]
    assert plan.planned[b.id].level == 0


def test_checkpoints_given_mark_the_plan_resuming_even_when_empty():
    a = a_plan_story(1, [a_plan_subtask(11)])
    levels = plan_levels([a], branch_prefix=PREFIX, base_branch=BASE)
    given = {"x": "checkpoint"}

    resumed = supervisor_plan([a], levels, {}, branch_prefix=PREFIX, base_branch=BASE, checkpoints={})
    fresh = supervisor_plan([a], levels, {}, branch_prefix=PREFIX, base_branch=BASE)
    copied = supervisor_plan([a], levels, {}, branch_prefix=PREFIX, base_branch=BASE, checkpoints=given)
    given["y"] = "later"

    assert (resumed.resuming, resumed.checkpoints) == (True, {})
    assert (fresh.resuming, fresh.checkpoints) == (False, {})
    assert (copied.resuming, copied.checkpoints) == (True, {"x": "checkpoint"})
