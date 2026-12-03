import re
from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.worktree_path import WORKTREE_PARTS, worktree_for


def test_worktree_parts_keep_their_value():
    assert WORKTREE_PARTS == (".claude", "worktrees")


@pytest.mark.parametrize("repo_dir, branch, worktree", [
    pytest.param(Path("/w/repo"), "m13/task-x", Path("/w/repo/.claude/worktrees/m13/task-x"), id="nested"),
    pytest.param(Path("/w/repo"), "main", Path("/w/repo/.claude/worktrees/main"), id="flat"),
    pytest.param(Path("/w/repo"), "a/b/c", Path("/w/repo/.claude/worktrees/a/b/c"), id="deep"),
])
def test_worktree_for_splits_the_branch_into_path_segments(repo_dir, branch, worktree):
    answer = worktree_for(repo_dir, branch)
    assert (answer, answer.parts[-len(branch.split("/")):], answer.is_absolute()) == (
        worktree, tuple(branch.split("/")), True)


def test_worktree_for_refuses_a_relative_repo_dir():
    message = "worktree_for needs an absolute repo_dir, got PosixPath('repo')"
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        worktree_for(Path("repo"), "main")
    assert str(raised.value) == message
