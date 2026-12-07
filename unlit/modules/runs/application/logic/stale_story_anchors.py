from collections.abc import Sequence

from unlit.modules.runs.application.logic.story_doneness import is_story_closed, is_subtask_done, remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan


def stale_story_anchors(stories: Sequence[StoryPlan]) -> list[tuple[StoryPlan, SubtaskPlan]]:
    """Each stale story paired with the subtask its rollup is re-run through, in the order given; the very objects.

    A story is stale when it is not closed and has no remaining subtask. Its anchor is the last of its subtasks, in
    order, that is done. A stale story with no done subtask (none at all, or all canceled or archived) is left out.
    """
    anchors: list[tuple[StoryPlan, SubtaskPlan]] = []
    for story in stories:
        if is_story_closed(story) or remaining_subtasks(story):
            continue
        done = [subtask for subtask in story.subtasks if is_subtask_done(subtask)]
        if done:
            anchors.append((story, done[-1]))
    return anchors
