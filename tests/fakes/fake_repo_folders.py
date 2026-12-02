from pathlib import Path


class FakeRepoFolders:
    """`RepoFolders`: `folders` maps a path as given to what it resolves to (a path not in it resolves to itself);
    only the resolved paths in `real` are folders. With `raises`, every `locate` raises it."""

    def __init__(self, folders: dict[Path, Path], real: set[Path], *, raises: BaseException | None = None) -> None:
        self.folders = folders
        self.real = real
        self.raises = raises

    def locate(self, path: Path) -> tuple[Path, bool]:
        if self.raises is not None:
            raise self.raises
        resolved = self.folders.get(path, path)
        return resolved, resolved in self.real
