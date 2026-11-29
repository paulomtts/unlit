from pathlib import Path
from typing import Protocol


class SourceFiles(Protocol):
    def real(self, base: Path, path: Path) -> Path:
        """`path` joined to the folder `base` (an absolute `path` stands alone), made absolute, its symlinks followed and
        its `..` collapsed; a tail that does not exist is kept as it is. Reads only."""
        ...

    def read(self, base: Path, path: Path) -> bytes | None:
        """The bytes of the regular file at `path` joined to `base`, symlinks followed; `None` when there is no file
        there or it is not a regular file (a folder). Reads only."""
        ...

    def write(self, base: Path, path: Path, data: bytes) -> None:
        """Write `data` in place to the file at `path` joined to `base`, its missing parent folders created and a symlink
        there followed, so an existing file keeps its mode; any failure raises."""
        ...

    def folder(self, path: str) -> bool:
        """Whether a folder exists at `path`, symlinks followed: `False` for a file or nothing. Reads only."""
        ...
