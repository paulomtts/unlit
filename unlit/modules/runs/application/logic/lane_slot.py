from unlit.modules.runs.application.logic.builds_a_base_alone import builds_a_base_alone
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


def takes_a_slot(story: StoryPlan, plan: SupervisorPlan) -> bool:
    """Whether the lane of `story` holds a concurrency slot while it runs.

    True for a story `plan` holds a pending entry for (a lane that drives subtasks) and for a story that must build its
    merged base alone; False for a story with nothing left, which answers its tip without waiting for a slot. A story
    with no pending entry and missing from `plan.roots` raises `KeyError`.
    """
    return story.id in plan.planned or builds_a_base_alone(story, plan.roots[story.id])
