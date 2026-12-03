from pathlib import Path

WORKTREE_PARTS = (".claude", "worktrees")
"""The folders, under the repository, that hold a run's worktrees."""


def worktree_for(repo_dir: Path, branch: str) -> Path:
    """`<repo_dir>/.claude/worktrees/<branch>`, each `/`-separated segment of `branch` one path segment.

    `repo_dir` must be absolute; a relative one raises `ValueError`, and the answer is then always absolute.
    """
    if not repo_dir.is_absolute():
        raise ValueError(f"worktree_for needs an absolute repo_dir, got {repo_dir!r}")
    return repo_dir.joinpath(*WORKTREE_PARTS, *branch.split("/"))
