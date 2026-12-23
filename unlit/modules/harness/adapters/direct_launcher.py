import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path

from unlit.infra.child_processes import ChildProcesses
from unlit.kernel.usage import ResourceUse
from unlit.modules.harness.domain.outcome import Outcome


class DirectLauncher:
    """Runs a harness process as it is, with no isolation around it; `monotonic` is read only to time a run."""

    def __init__(self, processes: ChildProcesses, monotonic: Callable[[], float]) -> None:
        self._processes = processes
        self._monotonic = monotonic

    def run_direct(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout: float,
        stdout_path: Path,
        on_spawn: Callable[[subprocess.Popen[bytes]], None] | None = None,
        env: Mapping[str, str] | None = None,
        pass_fds: tuple[int, ...] = (),
    ) -> Outcome:
        """Run `argv` in `cwd` with stdin at EOF and stdout and stderr in `stdout_path`; end it after `timeout` seconds.

        Refused before anything is created, started or timed, in this order: an empty `argv` (`ValueError`), a `cwd`
        that is not an existing directory (`NotADirectoryError`), a `timeout` that is not positive, `nan` included
        (`ValueError`). A missing executable raises `FileNotFoundError`. `on_spawn`, when given, is called once with the
        live process before any wait. If it raises, or if the wait is interrupted by any exception, the process and
        everything it started are killed and the error propagates. Otherwise the answer is an `Outcome`: a non-zero
        exit is a value; when `timeout` passes, the process and everything it started are killed, `timed_out` is true
        and `exit_code` is `None`. `argv` is a copy of the one given; `duration` is the second clock reading minus the
        first; the log stays on disk. The process's environment is exactly `env`, or this process's own when `env` is
        `None`; it also inherits the descriptors `pass_fds`. `usage` is the process's measured use, read once it is
        reaped (after the kill when `timeout` passed), with `wall_seconds` equal to `duration`, or `None` when it could
        not be measured.
        """
        if not argv:
            raise ValueError("launcher argv is empty: there is no program to run")
        if not cwd.is_dir():
            raise NotADirectoryError(
                f"launcher cwd is not a directory: {cwd} -- the worktree step runs "
                f"before any dispatch, so this is a bug above the launcher, not a "
                f"harness failure"
            )
        if not timeout > 0:
            raise ValueError(f"launcher timeout must be positive, got {timeout!r}")
        started = self._monotonic()
        if env is None and not pass_fds:
            process = self._processes.start(argv, cwd=cwd, stdout_path=stdout_path)
        else:
            process = self._processes.start(argv, cwd=cwd, stdout_path=stdout_path, env=env, pass_fds=pass_fds)
        if on_spawn is not None:
            try:
                on_spawn(process)
            except BaseException:
                self._processes.kill_tree(process)
                raise
        try:
            exit_code = self._processes.wait(process, timeout)
        except BaseException:
            self._processes.kill_tree(process)
            raise
        timed_out = exit_code is None
        if timed_out:
            self._processes.kill_tree(process)
        duration = self._monotonic() - started
        measured = self._processes.usage(process)
        return Outcome(
            argv=list(argv),
            exit_code=exit_code,
            timed_out=timed_out,
            duration=duration,
            stdout_path=stdout_path,
            usage=None if measured is None else ResourceUse(measured[0], measured[1], duration),
        )
