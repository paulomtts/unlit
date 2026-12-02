from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan


def is_subtask_done(subtask: SubtaskPlan) -> bool:
    """True when the subtask's board status is finished (`done`/`merged`, any case)."""
    return is_finished(subtask.status)


def is_story_closed(story: StoryPlan) -> bool:
    """True when the story's own board status is finished (`done`/`merged`, any case).

    A closed story is finished: its subtasks are never re-dispatched.
    """
    return is_finished(story.status)


def remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]:
    """The story's not-finished, in-play subtasks in census order; none if the story is closed.

    `canceled`/`archived` subtasks are out of play and never remaining work. Nothing is re-sorted.
    """
    if is_story_closed(story):
        return []
    return [
        subtask
        for subtask in story.subtasks
        if not is_subtask_done(subtask) and not is_out_of_play(subtask.status)
    ]
