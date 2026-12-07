from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.integration_order import integration_branch, merge_order
from unlit.modules.runs.application.logic.stack_geometry import stack_bases, story_root, subtask_branch
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.logic.story_levels import compute_levels
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.dry_run import DryRunPlan


def _story_row(story: StoryPlan, stories_by_id: Mapping[str, StoryPlan], prefix: str, base_branch: str) -> dict[str, Any]:
    bases = stack_bases(story, stories_by_id, prefix, base_branch)
    root = story_root(story, stories_by_id, prefix, base_branch)
    row: dict[str, Any] = {
        "story": story.id,
        "title": story.title,
        "root": root.branch,
        "subtasks": [
            {
                "id": subtask.id,
                "title": subtask.title,
                "status": subtask.status,
                "branch": subtask_branch(prefix, subtask),
                "base": bases[subtask.id],
            }
            for subtask in remaining_subtasks(story)
        ],
    }
    if root.kind == "merged":
        row["merged_from"] = list(root.blockers)
    return row


def compute_dry_run_plan(
    stories: Iterable[StoryPlan],
    *,
    repo_dir: Path,
    branch_prefix: str,
    base_branch: str,
    max_concurrent: int,
) -> DryRunPlan:
    """The plan `--dry-run` prints for a milestone's census.

    `stories` is read once, and a blocker cycle raises `DependencyCycleError` before any branch is derived. `levels`
    holds one row per dispatch level (`level`, `concurrent` = `min(len(level), max_concurrent)`, `stories`); each story
    row holds `story`, `title`, `root`, `subtasks` (its remaining subtasks, each with `id`, `title`, `status`, `branch`,
    `base`) and, only when its root is a merged base, `merged_from` (its in-milestone blockers in `blocked_by` order).
    Roots and bases are derived over every story of the census, finished ones included. `integrate` holds the
    integrate `branch`, its `worktree` under `repo_dir`, and the merge `order` of `merge_order`. `repo_dir` is only
    joined onto, and a relative one raises `ValueError`; `max_concurrent` is used as given.
    """
    stories = list(stories)
    assert_no_blocker_cycles(stories)
    stories_by_id = {story.id: story for story in stories}
    levels = [
        {
            "level": index,
            "concurrent": min(len(level), max_concurrent),
            "stories": [_story_row(story, stories_by_id, branch_prefix, base_branch) for story in level],
        }
        for index, level in enumerate(compute_levels(stories))
    ]
    branch = integration_branch(branch_prefix)
    return DryRunPlan(
        levels=levels,
        integrate={
            "branch": branch,
            "worktree": str(worktree_for(repo_dir, branch)),
            "order": [{"story": story.id, "tip": tip} for story, tip in merge_order(stories, branch_prefix, base_branch)],
        },
    )
