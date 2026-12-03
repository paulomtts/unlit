"""The starting binding table for one subtask's phases."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.subtask import SubtaskFacts


def subtask_context(
    subtask: SubtaskFacts,
    repo_dir: Path,
    commands: Sequence[str] = (),
    *,
    card: Card | None = None,
    parent_story: Card | None = None,
) -> dict[str, Any]:
    """A new binding table for one subtask's phases, keyed by the names the steps' parameters take.

    The keys, in order: `card` (the subtask's card id, never a `Card`), `card_details` and `parent_story_details` (the
    cards as given, or `None`), `branch`, `base` and `base_branch` (the same base branch under the two names steps and
    gates bind it by), `worktree` (the worktree path, `None` before there is one), `repo_dir`, and `commands` (a new
    list, the caller's sequence untouched). Every key is one of `RESERVED_CONTEXT_KEYS`; `spec_path` and `plan_path`
    are not set. Nothing is read and nothing is raised.
    """
    return {
        "card": subtask.card_id,
        "card_details": card,
        "parent_story_details": parent_story,
        "branch": subtask.branch,
        "base": subtask.base_branch,
        "base_branch": subtask.base_branch,
        "worktree": subtask.worktree_path,
        "repo_dir": repo_dir,
        "commands": list(commands),
    }
