from collections.abc import Sequence

from unlit.modules.runs.domain.census import StoryPlan


def milestone_card_ids(milestone_id: str, stories: Sequence[StoryPlan]) -> list[str]:
    """The cards a run's start flush covers: `milestone_id`, then each story's id followed by every one of its
    subtasks' ids, in the order given, done subtasks and closed stories included. A card already listed is not
    repeated; its first occurrence keeps its place."""
    ids = [milestone_id]
    for story in stories:
        ids.append(story.id)
        ids.extend(subtask.id for subtask in story.subtasks)
    return list(dict.fromkeys(ids))
