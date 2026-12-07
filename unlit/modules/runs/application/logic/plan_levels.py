from collections.abc import Sequence

from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.stack_geometry import stack_bases, story_tip
from unlit.modules.runs.application.logic.story_levels import compute_levels
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def plan_levels(stories: Sequence[StoryPlan], *, branch_prefix: str, base_branch: str) -> list[list[PlannedStory]]:
    """The pending stories' dispatch levels, each story planned with its level, its stack bases and its tip.

    `stories` is read once. A blocker cycle raises `DependencyCycleError` before any branch is derived. The levels are
    `compute_levels`' (pending stories only, census order within a level); bases and tips are derived against every
    story, finished ones included, so a story blocked by a finished story roots on that story's tip, and a story rooted
    on a merged base stacks its first subtask on that base's branch. Nothing pending gives `[]`.
    """
    stories = list(stories)
    assert_no_blocker_cycles(stories)
    stories_by_id = {story.id: story for story in stories}
    return [
        [
            PlannedStory(
                story=story,
                level=index,
                bases=stack_bases(story, stories_by_id, branch_prefix, base_branch),
                tip=story_tip(story, stories_by_id, branch_prefix, base_branch),
            )
            for story in level
        ]
        for index, level in enumerate(compute_levels(stories))
    ]
