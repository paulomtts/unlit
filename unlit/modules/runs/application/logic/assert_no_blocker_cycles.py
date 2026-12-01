from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import DependencyCycleError


def assert_no_blocker_cycles(stories: list[StoryPlan]) -> None:
    """Raise `DependencyCycleError` if the stories' `blocked_by` edges cycle; run it before any stack geometry.

    Depth-first from each story in input order; only blockers that are stories in `stories` are followed, finished
    or not. The message names the cycle's trail, from the first story of the cycle walked back to itself.
    """
    by_id = {story.id: story for story in stories}
    state: dict[str, str] = {}

    def walk(story_id: str, trail: list[str]) -> None:
        if state.get(story_id) == "done":
            return
        if state.get(story_id) == "visiting":
            cycle = trail[trail.index(story_id):] + [story_id]
            joined = " -> ".join(f"#{node}" for node in cycle)
            raise DependencyCycleError(
                f"dag: dependency cycle among stories {joined}"
                " — no stack can be rooted until it is broken"
            )
        state[story_id] = "visiting"
        for dep in by_id[story_id].blocked_by or []:
            if dep in by_id:
                walk(dep, [*trail, story_id])
        state[story_id] = "done"

    for story in stories:
        walk(story.id, [])
