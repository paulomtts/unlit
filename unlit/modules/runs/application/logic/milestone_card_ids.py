from collections.abc import Sequence

from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run


def milestone_card_ids(milestone_id: str, stories: Sequence[StoryPlan], recorded: Run | None = None) -> list[str]:
    """The cards a run's start flush covers: `milestone_id`, then each story's id followed by every one of its
    subtasks' ids, in the order given, done subtasks and closed stories included; then, when `recorded` is a run, for
    each of its story rows in row order but the rows `integrate` and `bases`, the row's card followed by the cards of
    its subtask rows, in row order. A card already listed is not repeated; its first occurrence keeps its place. With
    no `recorded`, the answer is the plan's cards alone."""
    ids = [milestone_id]
    for story in stories:
        ids.append(story.id)
        ids.extend(subtask.id for subtask in story.subtasks)
    if recorded is not None:
        for row in recorded.stories:
            if row.card_id in (INTEGRATE_STORY_ID, BASES_STORY_ID):
                continue
            ids.append(row.card_id)
            ids.extend(subtask.card_id for subtask in row.subtasks)
    return list(dict.fromkeys(ids))
