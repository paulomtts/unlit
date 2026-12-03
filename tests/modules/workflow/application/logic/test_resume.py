"""Unit: the reserved-key refusal of a walk's extra context, and the texts of a resume's checks."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.workflow.application.logic.resume import (
    checkpoint_label,
    mismatch_message,
    reserved_keys_error,
    worktree_branch_gone,
    worktree_readded,
    worktree_unrecoverable,
)
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord, SavedCheckpoint
from unlit.modules.workflow.domain.errors import GitError

ALL = ("card, card_details, parent_story_details, branch, base, base_branch, worktree, repo_dir, commands, spec_path, "
       "plan_path")
SAVED = SavedCheckpoint(
    "run-0", "card-1", 7, CheckpointRecord("task", "a" * 64, "turn", {"name": "run-0:card-1"}, datetime(2026, 12, 3, tzinfo=UTC), None)
)
LABEL = "checkpoint #7 of run run-0"
WT = Path("/abs/wt")


def refused(keys: str) -> tuple[None, str]:
    return None, f"extra_context supplies {keys}, which the engine owns (reserved: {ALL})"


@pytest.mark.parametrize("extra, expected", [
    pytest.param({}, None, id="no extra context is no refusal"),
    pytest.param({"merge_tip": "abc", "conflict_files": []}, None, id="keys the engine does not own are no refusal"),
    pytest.param({"worktree": "/x"}, refused("'worktree'"), id="one reserved key is refused"),
    pytest.param({"worktree": "/x", "merge_tip": "abc", "branch": "b"}, refused("'branch', 'worktree'"),
                 id="two reserved keys are refused sorted"),
    pytest.param({"base_branch": "main"}, refused("'base_branch'"), id="the base-branch alias is reserved"),
    pytest.param({"spec_path": "docs/x.md"}, refused("'spec_path'"), id="a document path is reserved"),
])
def test_reserved_keys_error(extra, expected):
    error = reserved_keys_error(extra)

    assert (None if error is None else (error.phase, str(error))) == expected


def test_mismatch_message():
    assert mismatch_message(SAVED, "task", "b" * 64) == (
        f"checkpoint card-1#7 was saved under digest {'a' * 64}, but workflow 'task' has digest {'b' * 64}"
    )


def test_checkpoint_label():
    assert checkpoint_label(SAVED) == LABEL


def test_worktree_warnings():
    error = GitError("fatal: not a git repository", argv=["status"], exit_code=128)

    assert [
        worktree_readded(LABEL, WT, "m1/task-9", "plan"),
        worktree_readded(LABEL, WT, "m1/task-9", None),
        worktree_branch_gone(LABEL, WT, "m1/task-9"),
        worktree_unrecoverable(LABEL, WT, error),
    ] == [
        "checkpoint #7 of run run-0: worktree /abs/wt was missing and was added again for branch 'm1/task-9'; "
        "resuming at 'plan'",
        "checkpoint #7 of run run-0: worktree /abs/wt was missing and was added again for branch 'm1/task-9'; "
        "nothing is left to run",
        "checkpoint #7 of run run-0 was not resumed (worktree /abs/wt is missing and branch 'm1/task-9' no longer "
        "exists); starting from the first phase",
        "checkpoint #7 of run run-0 was not resumed (worktree /abs/wt is missing and could not be added again: "
        "GitError: fatal: not a git repository (argv=['status'], exit_code=128)); starting from the first phase",
    ]
