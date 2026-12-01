from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.story_doneness import is_story_closed, remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import DependencyCycleError


def topological_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]:
    """`stories` grouped into dependency levels, each level in input order.

    A story is ready once every blocker is either outside `stories` (ignored) or already placed. The same `StoryPlan`
    objects come back; the input list is not touched. A cycle raises `DependencyCycleError` naming every unplaced
    story in input order.
    """
    ids = {story.id for story in stories}
    placed: set[str] = set()
    levels: list[list[StoryPlan]] = []
    rest = list(stories)
    while rest:
        ready = [
            story
            for story in rest
            if all(dep not in ids or dep in placed for dep in story.blocked_by or [])
        ]
        if not ready:
            listed = ", ".join(f"#{story.id}" for story in rest)
            raise DependencyCycleError(f"dag: dependency cycle among stories {listed}")
        levels.append(ready)
        placed.update(story.id for story in ready)
        rest = [story for story in rest if story.id not in placed]
    return levels


def compute_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]:
    """Dispatch levels: only stories that still have subtasks to run, in census order.

    A closed or out-of-play story, or one with no remaining subtasks, is dropped. Its id then sits outside the pending
    set, so a story it blocked is not held back by it.
    """
    pending = [
        story
        for story in stories
        if not is_story_closed(story)
        and not is_out_of_play(story.status)
        and remaining_subtasks(story)
    ]
    return topological_levels(pending)


def compute_integrate_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]:
    """Integrate levels: every story, finished or not."""
    return topological_levels(stories)
