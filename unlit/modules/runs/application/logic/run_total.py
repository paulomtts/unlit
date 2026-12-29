from collections.abc import Iterable, Sequence

from unlit.modules.runs.domain.census import StoryPlan


def run_total(stories: Sequence[StoryPlan], completed: Iterable[str]) -> int:
    """The number of distinct ids among the subtasks of every story of `stories`, whatever the status of the story or
    of the subtask, and the ids of `completed`; an id found more than once counts once. `completed` may be any
    iterable and is read once. Nothing given is changed and nothing is raised."""
    return len({subtask.id for story in stories for subtask in story.subtasks}.union(completed))
