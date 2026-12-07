from collections.abc import Iterable
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.already_done_entries import already_done_entries
from unlit.modules.runs.application.logic.dry_run_plan import compute_dry_run_plan
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.settings import DEFAULT_MAX_CONCURRENT


def dry_run_payload(
    stories: Iterable[StoryPlan],
    *,
    repo_dir: Path,
    branch_prefix: str,
    base_branch: str,
    max_concurrent: int = DEFAULT_MAX_CONCURRENT,
) -> dict[str, Any]:
    """A milestone's preview: `{"max_concurrent", "levels", "already_done", "integrate"}`, keys in that order.

    `stories` is read once. `levels` and `integrate` are `compute_dry_run_plan`'s over the same stories and arguments,
    `already_done` is `already_done_entries`', and `max_concurrent` is echoed as given. It raises what
    `compute_dry_run_plan` raises (`DependencyCycleError` for a blocker cycle, `ValueError` for a relative `repo_dir`)
    and nothing else.
    """
    stories = list(stories)
    plan = compute_dry_run_plan(
        stories, repo_dir=repo_dir, branch_prefix=branch_prefix, base_branch=base_branch, max_concurrent=max_concurrent,
    )
    return {
        "max_concurrent": max_concurrent,
        "levels": plan.levels,
        "already_done": already_done_entries(stories),
        "integrate": plan.integrate,
    }
