from collections.abc import Iterable

from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.story_doneness import is_story_closed, is_subtask_done, remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan


def already_done_entries(stories: Iterable[StoryPlan]) -> list[dict[str, str]]:
    """Everything in the census that never enters a dispatch level, in census order.

    A story whose status is out of play (`canceled`, `archived`, any case) is not listed, nor are its subtasks. A story
    that is closed, or that has no remaining subtask, is one `{"kind": "story", "id", "title"}` entry and its subtasks
    are not listed. Otherwise each finished subtask of the story is one `{"kind": "subtask", "id", "title", "story"}`
    entry, `story` its story's id; an out-of-play subtask is not listed. Keys are in the order named.
    """
    entries: list[dict[str, str]] = []
    for story in stories:
        if is_out_of_play(story.status):
            continue
        if is_story_closed(story) or not remaining_subtasks(story):
            entries.append({"kind": "story", "id": story.id, "title": story.title})
            continue
        entries.extend(
            {"kind": "subtask", "id": subtask.id, "title": subtask.title, "story": story.id}
            for subtask in story.subtasks
            if is_subtask_done(subtask)
        )
    return entries
