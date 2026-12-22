import os
import signal
import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

DRAIN_TIMEOUT = 2.0
"""Seconds `run_captured` waits for the streams of a killed child to end before it stops reading."""


class _MeasuredPopen(subprocess.Popen[Any]):
    """A `Popen` reaped with `os.wait4`: `usage` is `(cpu_seconds, peak_rss_kb)` once a wait has reaped it, else `None`.

    A non-blocking wait that finds it running keeps nothing. When the process was already reaped elsewhere
    (`ChildProcessError`), its exit status is 0, as with `Popen`, and nothing is kept.
    """

    usage: tuple[float, int] | None = None

    def _try_wait(self, wait_flags: int) -> tuple[int, int]:
        try:
            pid, status, used = os.wait4(self.pid, wait_flags)
        except ChildProcessError:
            return self.pid, 0
        if pid != 0:
            self.usage = (used.ru_utime + used.ru_stime, used.ru_maxrss)
        return pid, status


class ChildProcesses:
    """Child processes of this one: each started as the leader of a session of its own, waited on with a timeout, and
    killed together with every process it started. A child of `start`, `run_captured` or `run_measured` that a wait
    reaps keeps what it used, read with `usage`."""

    def __init__(self, drain_timeout: float = DRAIN_TIMEOUT) -> None:
        self._drain_timeout = drain_timeout

    def start(
        self,
        argv: list[str],
        *,
        cwd: Path,
        stdout_path: Path,
        env: Mapping[str, str] | None = None,
        pass_fds: tuple[int, ...] = (),
    ) -> subprocess.Popen[bytes]:
        """Start `argv` in `cwd` as the leader of a new session and process group, with no shell.

        stdin is at EOF; stdout and stderr both go to `stdout_path`, whose folder is created when missing and whose
        existing content is truncated. The child's environment is exactly `env`, or this process's own when `env` is
        `None`. The child also inherits the descriptors `pass_fds`. This process's own handles on the log and on stdin
        are closed before it returns. A missing executable raises `FileNotFoundError`, after the (empty) log is
        created. When a wait (`wait`, `communicate` or `kill_tree`) reaps the process, what it used can be read with
        `usage`.
        """
        stdout_path.parent.mkdir(parents=True, exist_ok=True)
        with stdout_path.open("wb") as log, open(os.devnull, "rb") as devnull:
            return _MeasuredPopen(
                argv,
                cwd=cwd,
                env=None if env is None else dict(env),
                pass_fds=pass_fds,
                stdin=devnull,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )

    def wait(self, process: subprocess.Popen[bytes], timeout: float) -> int | None:
        """The exit code of `process`, or `None` when `timeout` seconds pass first; the process is then left running."""
        try:
            return process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return None

    def kill_tree(self, process: subprocess.Popen[Any]) -> None:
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

    def usage(self, process: object) -> tuple[float, int] | None:
        """`(cpu_seconds, peak_rss_kb)` of `process` as the wait that reaped it reported them: the user plus system CPU
        seconds of it and of every descendant it waited for, and the peak resident memory, in KiB, of the largest single
        one of them.

        `None` when no wait recorded one: a process not started by `start`, `run_captured` or `run_measured` (any other
        object included), one not yet reaped, one reaped only by `poll()` or by garbage collection, or one already
        reaped elsewhere.
        """
        return process.usage if isinstance(process, _MeasuredPopen) else None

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

    def run_captured(
        self,
        argv: list[str],
        *,
        cwd: Path,
        env: Mapping[str, str],
        timeout: float,
        on_spawn: Callable[[subprocess.Popen[str]], None] | None = None,
    ) -> tuple[int | None, str, str]:
        """`(exit_code, stdout, stderr)`: the first three values `run_measured` answers for the same arguments, with
        the same streams, decoding, timeout, exceptions and `on_spawn`."""
        exit_code, stdout, stderr, _ = self.run_measured(argv, cwd=cwd, env=env, timeout=timeout, on_spawn=on_spawn)
        return exit_code, stdout, stderr

    def run_measured(
        self,
        argv: list[str],
        *,
        cwd: Path,
        env: Mapping[str, str],
        timeout: float,
        on_spawn: Callable[[subprocess.Popen[str]], None] | None = None,
    ) -> tuple[int | None, str, str, tuple[float, int] | None]:
        """Run `argv` in `cwd` as the leader of a new session, with no shell, exactly `env` as its environment and stdin
        on the null device, and return `(exit_code, stdout, stderr, usage)`; the exit code is negative when a signal ended it.

        Both streams are read to their end as UTF-8, undecodable bytes replaced by U+FFFD, `\\r\\n` and a lone `\\r`
        read as `\\n`. When `timeout` seconds pass before the child ends and both streams close, the child is killed
        together with every process it started that stayed in its group, and what is left of both streams is read for
        at most the drain timeout: a process that left the group and holds a stream open ends the read, both streams are
        then closed and what was read is returned. The exit code is `None`; the child is not reaped before that
        decision, so a child that exited but left a process holding a stream open still has its group killed. Any
        other exception while waiting kills the group and
        propagates. A missing executable, a non-executable file or a missing `cwd` raise the `OSError` of starting it,
        and leave no process. `on_spawn`, when given, is called with the started process before any wait.

        `usage` is what `usage(process)` answers once the child is reaped, on the timeout path after it is killed: a
        `(cpu_seconds, peak_rss_kb)` pair, or `None` when no wait recorded one.
        """
        with _MeasuredPopen(
            argv,
            cwd=cwd,
            env=dict(env),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        ) as process:
            try:
                if on_spawn is not None:
                    on_spawn(process)
                stdout, stderr = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                self.kill_tree(process)
                stdout, stderr = self._drain(process)
                return None, stdout, stderr, self.usage(process)
            except BaseException:
                self.kill_tree(process)
                raise
            return process.returncode, stdout, stderr, self.usage(process)

    def _drain(self, process: subprocess.Popen[str]) -> tuple[str, str]:
        try:
            return process.communicate(timeout=self._drain_timeout)
        except subprocess.TimeoutExpired as error:
            for stream in (process.stdout, process.stderr):
                if stream is not None:
                    stream.close()
            return _text(error.stdout), _text(error.stderr)


def _text(data: bytes | str | None) -> str:
    if data is None:
        return ""
    if isinstance(data, bytes):
        data = data.decode("utf-8", errors="replace")
    return data.replace("\r\n", "\n").replace("\r", "\n")
