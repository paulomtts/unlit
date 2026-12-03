from pathlib import Path

from unlit.infra.files import LocalFiles

STDOUT_LOG = "stdout.log"
"""The name of a suite's stdout log in its folder."""

STDERR_LOG = "stderr.log"
"""The name of a suite's stderr log in its folder."""


class LocalSuiteLogs:
    """A suite's two logs as the files `STDOUT_LOG` and `STDERR_LOG` of its folder, written as UTF-8."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def start(self, log_dir: Path) -> None:
        """Create, or empty, both logs in the existing folder `log_dir`; a missing folder raises `FileNotFoundError`
        naming the stdout log, before the stderr log is touched."""
        self._files.write_text(log_dir / STDOUT_LOG, "")
        self._files.write_text(log_dir / STDERR_LOG, "")

    def append(self, log_dir: Path, stdout: str, stderr: str) -> None:
        """Append `stdout` to the stdout log, then `stderr` to the stderr log, each closed before the next; `OSError`
        propagates."""
        self._files.append_text(log_dir / STDOUT_LOG, stdout)
        self._files.append_text(log_dir / STDERR_LOG, stderr)
