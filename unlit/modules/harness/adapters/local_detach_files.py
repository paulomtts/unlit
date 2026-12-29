from collections.abc import Callable
from pathlib import Path

from unlit.infra.private_files import open_private as system_open_private
from unlit.infra.private_files import replace_private as system_replace_private

FILE_MODE = 0o600
"""The mode of every log and report: they can quote prompts and paths, so they are the operator's alone."""


class LocalDetachFiles:
    """A detached run's log and report on disk, each at exactly `FILE_MODE` whatever the umask."""

    def __init__(
        self,
        open_private: Callable[..., None] = system_open_private,
        replace_private: Callable[[Path, str, int, str], None] = system_replace_private,
    ) -> None:
        self._open_private = open_private
        self._replace_private = replace_private

    def open_log(self, path: Path, *, exclusive: bool) -> None:
        """Make sure the log at `path` exists at mode 0600: created empty when missing, its content kept otherwise; with
        `exclusive` an existing file raises `FileExistsError` and is left as it was. The folder is not created."""
        self._open_private(path, FILE_MODE, exclusive=exclusive)

    def replace_whole(self, path: Path, text: str) -> None:
        """Replace the file at `path` with exactly `text`, at mode 0600, in one step; no temp file stays, and on a
        failure an earlier file is kept and the `OSError` raised. The folder is not created."""
        self._replace_private(path, text, FILE_MODE, ".report-")

    def remove(self, path: Path) -> None:
        """Remove the file at `path`; one already missing is no error, and any other `OSError` raises."""
        path.unlink(missing_ok=True)
