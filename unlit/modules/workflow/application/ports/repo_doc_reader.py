from pathlib import Path
from typing import Protocol

from unlit.modules.workflow.domain.prompt import RepoDocuments


class RepoDocReader(Protocol):
    """Where a repository's conventions documents are read from."""

    def read(self, worktree: Path | None, repo_dir: Path) -> RepoDocuments:
        """The conventions documents of `worktree` when it is a folder that exists, else of `repo_dir`."""
        ...
