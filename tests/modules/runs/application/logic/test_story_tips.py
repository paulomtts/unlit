from tests.modules.runs.builders import a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.story_tips import story_tips


def test_story_tips_name_every_story_with_subtasks_in_census_order():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status="done")
    empty = a_plan_story(2, [], blocked_by=[a.id])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[a.id])

    tips = story_tips([a, empty, c], branch_prefix="m3", base_branch="main")

    assert tips == [
        {"story": a.id, "tip": subtask_branch("m3", a.subtasks[-1])},
        {"story": c.id, "tip": subtask_branch("m3", c.subtasks[-1])},
    ]
