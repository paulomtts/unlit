from unlit.modules.runs.application.logic.story_doneness import is_story_closed
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.stack import RootPlan


def builds_a_base_alone(story: StoryPlan, root_plan: RootPlan) -> bool:
    """Whether a story with no subtasks must still build its merged base.

    True exactly when `root_plan` is `merged`, the story has no subtasks and it is not closed (`done`/`merged`, any
    case). Such a story is in no wave, yet a story it blocks stacks on its root, so its branch must exist before that
    dependent runs. A story with any subtask builds its base in its own lane; a closed story is left alone.
    """
    return root_plan.kind == "merged" and not story.subtasks and not is_story_closed(story)
