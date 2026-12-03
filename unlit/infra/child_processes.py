import os
import signal
import subprocess
from pathlib import Path


class ChildProcesses:
    """Child processes of this one: each started as the leader of a session of its own, waited on with a timeout, and
    killed together with every process it started."""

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

    def kill_tree(self, process: subprocess.Popen[bytes]) -> None:
        """SIGKILL `process`'s process group, so it and every process it started that stayed in its group die, then reap it.

        A process already reaped (`returncode` set) is not signalled at all, since its pid may belong to a stranger by
        now. When the group cannot be read (the process is gone) or is this process's own group, only `process.kill()` is
        called: this process's own group is never signalled. `process.wait()` runs afterwards, so no zombie is
        left. A process that is already gone is not an error.
        """
        if process.returncode is not None:
            return
        try:
            group: int | None = os.getpgid(process.pid)
        except (ProcessLookupError, PermissionError):
            group = None
        if group is not None and group != os.getpgid(0):
            os.killpg(group, signal.SIGKILL)
        else:
            process.kill()
        process.wait()

    def run_silently(self, argv: list[str], *, timeout: float) -> int:
        """Run `argv` to its end in `/`, as the leader of a new session, with no shell and stdin, stdout and stderr all
        on the null device, and return its exit code, negative when a signal ended it.

        `OSError` (a missing executable is `FileNotFoundError`) propagates. When `timeout` seconds pass first, the child
        is killed together with every process it started that stayed in its group, and `subprocess.TimeoutExpired` is
        raised.
        """
        with subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd="/",
            start_new_session=True,
        ) as process:
            try:
                return process.wait(timeout=timeout)
            except BaseException:
                self.kill_tree(process)
                raise
