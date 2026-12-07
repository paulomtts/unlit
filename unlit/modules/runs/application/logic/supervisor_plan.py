from collections.abc import Mapping, Sequence
from typing import Any

from unlit.modules.runs.application.logic.stack_geometry import story_root, story_tip
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan


def supervisor_plan(
    stories: Sequence[StoryPlan],
    levels: Sequence[Sequence[PlannedStory]],
    rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]],
    *,
    branch_prefix: str,
    base_branch: str,
    checkpoints: Mapping[str, Any] | None = None,
) -> SupervisorPlan:
    """A `SupervisorPlan`: every census story's root and tip beside the pending waves and their rows.

    `stories` becomes a tuple in census order and `levels` tuples; `roots` and `tips` cover every story, finished ones
    included, derived against all of them; `rows` is kept as given. `checkpoints` is copied into a new dict (`{}` for
    `None`), and the plan is `resuming` whenever `checkpoints` is given, even empty. Refuses nothing: run
    `plan_levels`, which checks for blocker cycles, first.
    """
    stories = tuple(stories)
    by_id = {story.id: story for story in stories}
    return SupervisorPlan(
        stories=stories,
        levels=tuple(tuple(level) for level in levels),
        roots={story.id: story_root(story, by_id, branch_prefix, base_branch) for story in stories},
        tips={story.id: story_tip(story, by_id, branch_prefix, base_branch) for story in stories},
        rows=rows,
        checkpoints=dict(checkpoints or {}),
        resuming=checkpoints is not None,
    )
