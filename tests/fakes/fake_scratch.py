from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

DEFAULT_PATH = Path("/scratch/unlit-docs-commit-fake/commit")


class FakeScratch:
    """`Scratch` in memory, journaling each holding; nothing touches the disk.

    `holding(content)` appends `content` to `written` and `["hold", str(path)]` to `journal`, yields `path`, and on leaving
    appends `["release", str(path)]` whatever the block raised; the block's exception propagates. `journal` is the list
    given, kept as that very object (pass `FakeGitPort.calls` to read holds interleaved with git argvs), else a new list."""

    def __init__(self, path: Path = DEFAULT_PATH, journal: list[list[str]] | None = None) -> None:
        self.path = path
        self.journal: list[list[str]] = journal if journal is not None else []
        self.written: list[bytes] = []

    @contextmanager
    def holding(self, content: bytes) -> Iterator[Path]:
        self.written.append(content)
        self.journal.append(["hold", str(self.path)])
        try:
            yield self.path
        finally:
            self.journal.append(["release", str(self.path)])
