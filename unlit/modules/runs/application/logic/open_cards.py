from collections.abc import Sequence

from unlit.modules.runs.application.logic.stack_geometry import story_root
from unlit.modules.runs.application.logic.story_doneness import is_story_closed, remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.resume import OpenCard


def open_cards(stories: Sequence[StoryPlan], *, branch_prefix: str, base_branch: str) -> list[OpenCard]:
    """Every card a resume may continue, with the workflow its checkpoint must match, in census order.

    For each story: each of its remaining subtasks under `task`, in order; then, when the story is not closed and roots
    on a merged base, its resolver `base-<story id>` under `integrate`. Roots are derived against every story given.
    Run `assert_no_blocker_cycles` first: a cycle met here raises `DependencyCycleError`.
    """
    stories = list(stories)
    by_id = {story.id: story for story in stories}
    cards: list[OpenCard] = []
    for story in stories:
        cards.extend(OpenCard(subtask.id, "task") for subtask in remaining_subtasks(story))
        if story_root(story, by_id, branch_prefix, base_branch).kind == "merged" and not is_story_closed(story):
            cards.append(OpenCard(f"base-{story.id}", "integrate"))
    return cards
