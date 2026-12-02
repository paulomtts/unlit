import os
import subprocess
from pathlib import Path


class ChildProcesses:
    """Child processes of this one: each started as the leader of a session of its own and waited on with a timeout."""

    def start(self, argv: list[str], *, cwd: Path, stdout_path: Path) -> subprocess.Popen[bytes]:
        """Start `argv` in `cwd` as the leader of a new session and process group, with no shell.

        stdin is at EOF; stdout and stderr both go to `stdout_path`, whose folder is created when missing and whose
        existing content is truncated. The child inherits this process's environment. This process's own handles on the
        log and on stdin are closed before it returns. A missing executable raises `FileNotFoundError`, after the (empty)
        log is created.
        """
        stdout_path.parent.mkdir(parents=True, exist_ok=True)
        with stdout_path.open("wb") as log, open(os.devnull, "rb") as devnull:
            return subprocess.Popen(
                argv, cwd=cwd, stdin=devnull, stdout=log, stderr=subprocess.STDOUT, start_new_session=True
            )

    def wait(self, process: subprocess.Popen[bytes], timeout: float) -> int | None:
        """The exit code of `process`, or `None` when `timeout` seconds pass first; the process is then left running."""
        try:
            return process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return None
