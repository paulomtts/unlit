import os
import shutil
import subprocess
import time
from collections.abc import Callable, Mapping
from pathlib import Path

from unlit.infra.child_processes import ChildProcesses
from unlit.infra.files import LocalFiles
from unlit.kernel.usage import ResourceUse
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.domain.child_environment import ChildEnvironment
from unlit.modules.workflow.domain.command_result import CommandResult

VERIFY_TIMEOUT = 3600.0
"""Seconds a verification command gets before it is killed, with everything it started, and read as timed out."""


class _TreeKill:
    def __init__(self, processes: ChildProcesses, process: subprocess.Popen[str]) -> None:
        self._processes = processes
        self._process = process

    def kill(self) -> None:
        self._processes.kill_tree(self._process)


class SubprocessCommandRunner:
    """Runs a verification command as a real child process in a session of its own, under a copy of `environment` (the
    parent environment every child is given), for at most `timeout` seconds, and measures its wall seconds with
    `monotonic`."""

    def __init__(
        self,
        processes: ChildProcesses,
        environment: Mapping[str, str],
        files: LocalFiles,
        timeout: float = VERIFY_TIMEOUT,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._processes = processes
        self._environment = ChildEnvironment(environment)
        self._path = environment.get("PATH", os.defpath)
        self._files = files
        self._timeout = timeout
        self._monotonic = monotonic

    def is_directory(self, path: str) -> bool:
        """Whether a folder exists at `path`, symlinks followed."""
        return self._files.is_folder(Path(path))

    def resolves(self, program: str, cwd: str) -> bool:
        """Whether `program` can be run from `cwd`: a name holding no `/` is found on the environment's `PATH` (else
        `os.defpath`) or is a file in `cwd`; an absolute path is a file; any other path is a file under `cwd`. Nothing is
        resolved against this process's own working folder."""
        if "/" not in program:
            if shutil.which(program, path=self._path) is not None:
                return True
            return self._files.is_file(Path(cwd) / program)
        if Path(program).is_absolute():
            return self._files.is_file(Path(program))
        return self._files.is_file(Path(cwd) / program)

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None, nice: int = 0) -> CommandResult:
        """Run `argv` in `cwd` with no shell, under the parent environment less any inherited `UNLIT_RUN_ID` and
        `UNLIT_CARD_ID`, with `env` laid over it, and return its `CommandResult`. With `nice` above 0, `nice` found on
        the environment's `PATH` (else `os.defpath`) and the command's program found as it will be started (a name on
        the child's `PATH`, a path as a file under `cwd`), the child is that `nice`, by its absolute path, with
        `-n <nice>` before `argv`; otherwise it is `argv` as given. The result never names `nice`. A command still
        running after the timeout is killed with everything it started and answered with `CommandResult.timed_out`.
        `FileNotFoundError`, `PermissionError` or `NotADirectoryError` propagates when it cannot be started. Called
        inside a bridge call, the command is attached to the call's `LaunchHandle`: cancelling the call kills the
        command and everything it started, and a command started after the cancel is killed at once; it then answers
        the signal's exit code. The result, timed out or not, carries the command's usage: its CPU seconds and peak
        resident memory as reaped, and its wall seconds measured with `monotonic` around the run; it is `None` when no
        wait recorded one."""
        handle = ThreadBridge.current_handle()

        def attach(process: subprocess.Popen[str]) -> None:
            if handle is not None:
                handle.attach(_TreeKill(self._processes, process))

        child = self._environment.with_overlay(env)
        argv = self._niced(argv, cwd, child, nice)
        started = self._monotonic()
        code, stdout, stderr, measured = self._processes.run_measured(
            argv, cwd=Path(cwd), env=child, timeout=self._timeout, on_spawn=attach
        )
        wall_seconds = self._monotonic() - started
        usage = ResourceUse(measured[0], measured[1], wall_seconds) if measured is not None else None
        if code is None:
            return CommandResult.timed_out(self._timeout, stdout, stderr, usage)
        return CommandResult(code, stdout, stderr, usage)

    def _niced(self, argv: list[str], cwd: str, child: Mapping[str, str], nice: int) -> list[str]:
        if nice <= 0 or not argv:
            return argv
        program = shutil.which("nice", path=self._path)
        command = argv[0] if "/" not in argv[0] else str(Path(cwd) / argv[0])
        if program is None or shutil.which(command, path=child.get("PATH", os.defpath)) is None:
            return argv
        return [program, "-n", str(nice), *argv]
