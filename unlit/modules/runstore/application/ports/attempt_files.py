from pathlib import Path
from typing import Protocol


class AttemptFiles(Protocol):
    def read_text(self, path: Path) -> str | None:
        """`path`'s text decoded as UTF-8, invalid bytes replaced; `None` when `path` is no regular file or cannot be
        read. An empty file is `""`. Creates nothing."""
        ...

    def read_bytes(self, path: Path, offset: int) -> bytes:
        """`path`'s bytes from `offset` to its current end; `b""` when the file is shorter, missing, a folder or
        unreadable. Opens it read-only; creates nothing."""
        ...

    def step_attempts(self, run_id: str, card: str, phase: str) -> dict[int, Path]:
        """The `<phase>.N` folders of `card` in run `run_id`, ascending by `N`: the contiguous ones from 1, a plain file
        ending the scan, each with its path. `{}` when there are none. Creates nothing."""
        ...
