from collections.abc import Mapping

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.task_branch import task_branch
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.stack import RootPlan


def subtask_branch(prefix: str, subtask: SubtaskPlan) -> str:
    """The branch a subtask's work lives on: `subtask.branch` when it is set, else `task_branch(prefix, subtask)`.

    A set branch is answered as it is, whatever the prefix, title and id. Only the derived path reads the id, and it
    raises `task_branch`'s `ValueError` for an id that is not a card id.
    """
    if subtask.branch is not None:
        return subtask.branch
    return task_branch(prefix, subtask)


def base_branch_name(prefix: str, story: StoryPlan) -> str:
    """The branch a multi-blocker story's merged base lives on: `<prefix>/base-<short_id(story.id)>`.

    `short_id` refuses a story id that is not a card id.
    """
    return f"{prefix}/base-{short_id(story.id)}"


def story_tip(
    story: StoryPlan,
    stories_by_id: Mapping[str, StoryPlan],
    prefix: str,
    base_branch: str,
    seen: set[str] | None = None,
) -> str:
    """The branch a story's stack ends on, what a dependent story roots from.

    The last subtask of the full ordered list, whatever its status. A story with no subtasks falls through to its own
    root with the same `seen`. Run `assert_no_blocker_cycles` first.
    """
    if story.subtasks:
        return subtask_branch(prefix, story.subtasks[-1])
    return story_root(story, stories_by_id, prefix, base_branch, seen).branch


def story_root(
    story: StoryPlan,
    stories_by_id: Mapping[str, StoryPlan],
    prefix: str,
    base_branch: str,
    seen: set[str] | None = None,
) -> RootPlan:
    """Where a story's stack starts: the base, one blocker's tip, or a merged base.

    No in-milestone blocker roots on `base_branch`; exactly one roots on that blocker's tip; two or more root on the
    story's own `base_branch_name`. A blocker's status never matters. Run `assert_no_blocker_cycles` first; meeting a
    story already in `seen` raises `DependencyCycleError`.
    """
    seen = set() if seen is None else seen
    if story.id in seen:
        raise DependencyCycleError(
            f"dag: dependency cycle reached story #{story.id} while computing its stack root"
        )
    seen.add(story.id)
    blockers = tuple(
        dep for dep in dict.fromkeys(story.blocked_by or []) if dep in stories_by_id
    )
    if not blockers:
        return RootPlan("base", base_branch, ())
    if len(blockers) > 1:
        return RootPlan("merged", base_branch_name(prefix, story), blockers)
    tip = story_tip(stories_by_id[blockers[0]], stories_by_id, prefix, base_branch, seen)
    return RootPlan("tip", tip, blockers)


def stack_bases(
    story: StoryPlan,
    stories_by_id: Mapping[str, StoryPlan],
    prefix: str,
    base_branch: str,
) -> dict[str, str]:
    """Each subtask id mapped to the branch it stacks on, in census order.

    The first subtask stacks on the story's root; every other one on the previous subtask in the full list, whatever
    its status. The root is computed even for a story with no subtasks, so its errors surface. Run
    `assert_no_blocker_cycles` first.
    """
    root = story_root(story, stories_by_id, prefix, base_branch).branch
    ordered = story.subtasks
    return {
        subtask.id: root if index == 0 else subtask_branch(prefix, ordered[index - 1])
        for index, subtask in enumerate(ordered)
    }
