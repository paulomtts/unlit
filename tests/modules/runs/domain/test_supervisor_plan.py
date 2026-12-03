from tests.modules.runs.builders import a_story_plan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan


def a_planned(story_id: str, level: int) -> PlannedStory:
    return PlannedStory(story=a_story_plan(story_id), level=level, bases={f"{story_id}1": "main"}, tip=f"m3/{story_id}")


def test_planned_is_every_pending_story_by_id_in_wave_order():
    c, a = a_planned("c", 0), a_planned("a", 0)
    b = a_planned("b", 1)

    plan = SupervisorPlan(stories=(a.story, b.story, c.story), levels=((c, a), (b,)), roots={}, tips={}, rows={})

    assert list(plan.planned) == ["c", "a", "b"]
    assert plan.planned == {"c": c, "a": a, "b": b}


def test_a_supervisor_plan_has_no_checkpoints_and_is_not_resuming_by_default():
    plan = SupervisorPlan(stories=(), levels=(), roots={}, tips={}, rows={})
    other = SupervisorPlan(stories=(), levels=(), roots={}, tips={}, rows={})

    assert plan.checkpoints == {}
    assert plan.resuming is False
    assert plan.checkpoints is not other.checkpoints
