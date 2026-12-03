"""The facts of one subtask its phases' arguments are bound from."""

from pathlib import Path
from typing import Protocol


class SubtaskFacts(Protocol):
    """The facts of one subtask the walk binds its phases' arguments from: its card id, its branch, the branch it is
    based on, and its worktree, `None` before there is one."""

    @property
    def card_id(self) -> str: ...

    @property
    def branch(self) -> str: ...

    @property
    def base_branch(self) -> str: ...

    @property
    def worktree_path(self) -> Path | None: ...
