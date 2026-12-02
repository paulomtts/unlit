from pathlib import Path
from typing import Protocol


class RepoFolders(Protocol):
    def locate(self, path: Path) -> tuple[Path, bool]:
        """`path` with `~` expanded, made absolute, its symlinks followed and its `..` collapsed, and whether a folder
        exists there. Creates nothing."""
        ...
