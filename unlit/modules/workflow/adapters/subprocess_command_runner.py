import os
import shutil
from collections.abc import Mapping
from pathlib import Path

from unlit.infra.child_processes import ChildProcesses
from unlit.infra.files import LocalFiles
from unlit.modules.workflow.domain.child_environment import ChildEnvironment
from unlit.modules.workflow.domain.command_result import CommandResult

VERIFY_TIMEOUT = 3600.0
"""Seconds a verification command gets before it is killed, with everything it started, and read as timed out."""


class SubprocessCommandRunner:
    """Runs a verification command as a real child process in a session of its own, under a copy of `environment` (the
    parent environment every child is given), for at most `timeout` seconds."""

    def __init__(
        self,
        processes: ChildProcesses,
        environment: Mapping[str, str],
        files: LocalFiles,
        timeout: float = VERIFY_TIMEOUT,
    ) -> None:
        self._processes = processes
        self._environment = ChildEnvironment(environment)
        self._path = environment.get("PATH", os.defpath)
        self._files = files
        self._timeout = timeout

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

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        """Run `argv` in `cwd` with no shell, under the parent environment less any inherited `UNLIT_RUN_ID` and
        `UNLIT_CARD_ID`, with `env` laid over it, and return its `CommandResult`. A command still running after the
        timeout is killed with everything it started and answered with `CommandResult.timed_out`. `FileNotFoundError`,
        `PermissionError` or `NotADirectoryError` propagates when it cannot be started."""
        code, stdout, stderr = self._processes.run_captured(
            argv, cwd=Path(cwd), env=self._environment.with_overlay(env), timeout=self._timeout
        )
        if code is None:
            return CommandResult.timed_out(self._timeout, stdout, stderr)
        return CommandResult(code, stdout, stderr)
