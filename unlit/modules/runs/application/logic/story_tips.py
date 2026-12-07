from collections.abc import Sequence

from unlit.modules.runs.application.logic.stack_geometry import story_tip
from unlit.modules.runs.domain.census import StoryPlan


def story_tips(stories: Sequence[StoryPlan], *, branch_prefix: str, base_branch: str) -> list[dict[str, str]]:
    """`{"story": id, "tip": <the branch its stack ends on>}` for every story that has subtasks, finished ones
    included, in census order. A story with no subtasks is left out. Run `assert_no_blocker_cycles` first."""
    stories = list(stories)
    stories_by_id = {story.id: story for story in stories}
    return [
        {"story": story.id, "tip": story_tip(story, stories_by_id, branch_prefix, base_branch)}
        for story in stories
        if story.subtasks
    ]
