from collections.abc import Iterable

from unlit.modules.runs.application.logic.stack_geometry import story_tip
from unlit.modules.runs.application.logic.story_levels import compute_integrate_levels
from unlit.modules.runs.domain.census import StoryPlan


def integration_branch(branch_prefix: str) -> str:
    """`<branch_prefix>-integrate`: the one branch every story tip is merged into."""
    return f"{branch_prefix}-integrate"


def merge_order(stories: Iterable[StoryPlan], branch_prefix: str, base_branch: str) -> list[tuple[StoryPlan, str]]:
    """Each story that has subtasks, paired with its `story_tip`, in integrate order.

    `stories` is read once. Levels come from `compute_integrate_levels` over every story, finished or not, each level
    in census order; a story with no subtasks is left out. Run `assert_no_blocker_cycles` first.
    """
    stories = list(stories)
    stories_by_id = {story.id: story for story in stories}
    return [
        (story, story_tip(story, stories_by_id, branch_prefix, base_branch))
        for level in compute_integrate_levels(stories)
        for story in level
        if story.subtasks
    ]
