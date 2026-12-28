from pathlib import Path
from typing import Protocol


class DetachFiles(Protocol):
    def open_log(self, path: Path, *, exclusive: bool) -> None:
        """Make sure the log at `path` exists at mode exactly 0600, whatever the umask: created empty when missing, its
        content kept otherwise. With `exclusive`, an existing file raises `FileExistsError` (its `filename` the path)
        and is left as it was. The folder is not created; any `OSError` raises."""
        ...

    def replace_whole(self, path: Path, text: str) -> None:
        """Replace the file at `path` with exactly `text`, at mode 0600, in one step: a reader sees no file or a whole
        one, and no temp file stays. The folder is not created; on an `OSError` an earlier file is kept and the error
        raises."""
        ...

    def remove(self, path: Path) -> None:
        """No file is at `path` afterwards; one already missing is no error. Any other `OSError` raises."""
        ...
