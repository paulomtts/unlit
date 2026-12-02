from pathlib import Path

from unlit.infra.files import LocalFiles


class LocalRepoFolders:
    """Repository folders on this machine. Reads only whether a folder is there; creates nothing."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def locate(self, path: Path) -> tuple[Path, bool]:
        """`path` with `~` expanded, made absolute against the current folder, its symlinks followed and its `..`
        collapsed, and whether a folder exists there; a file, or nothing, is `False`."""
        resolved = self._files.real_path(self._files.expand_user(path))
        return resolved, self._files.is_folder(resolved)
