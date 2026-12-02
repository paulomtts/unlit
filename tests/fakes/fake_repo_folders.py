from pathlib import Path


class FakeRepoFolders:
    """`RepoFolders`: `folders` maps a path as given to what it resolves to (a path not in it resolves to itself);
    only the resolved paths in `real` are folders."""

    def __init__(self, folders: dict[Path, Path], real: set[Path]) -> None:
        self.folders = folders
        self.real = real

    def locate(self, path: Path) -> tuple[Path, bool]:
        resolved = self.folders.get(path, path)
        return resolved, resolved in self.real
