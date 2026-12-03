from pathlib import Path

from unlit.infra.files import LocalFiles

TAIL_BYTES = 16384
"""How many bytes of a log's end `LocalLogTail.tail` reads."""


class LocalLogTail:
    """A log's end on this machine, read-only: it creates and changes nothing."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def tail(self, path: Path) -> str | None:
        """The last `TAIL_BYTES` bytes of `path` (the whole file when shorter, `""` when empty), decoded as UTF-8 with
        invalid bytes, a character cut at the window's start included, replaced by U+FFFD. `None` when the file cannot
        be read: missing, a folder, or any other `OSError`."""
        data = self._files.read_end(path, TAIL_BYTES)
        return None if data is None else data.decode("utf-8", errors="replace")
