import subprocess
from collections.abc import Mapping
from pathlib import Path

from unlit.infra.child_processes import ChildProcesses
from unlit.infra.held_folders import HeldFolders
from unlit.modules.harness.adapters.launchers import Launchers
from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.harness.domain.published import LaunchHandle


class GroupKill:
    """A started process as a `Killable`: `kill()` ends it and every process it started that stayed in its group, then
    reaps it. A process already reaped is not signalled, and asking again is not an error."""

    def __init__(self, processes: ChildProcesses, process: subprocess.Popen[bytes]) -> None:
        self._processes = processes
        self._process = process

    def kill(self) -> None:
        self._processes.kill_tree(self._process)


TEMP_VARIABLES = ("TMPDIR", "CLAUDE_CODE_TMPDIR")
"""The variables that name a harness process's temp folder."""


class LocalProcessLauncher:
    """Starts harness processes on this host through the launcher of each launcher mode."""

    def __init__(
        self, launchers: Launchers, processes: ChildProcesses, temps: HeldFolders, environment: Mapping[str, str]
    ) -> None:
        self._launchers = launchers
        self._processes = processes
        self._temps = temps
        self._environment = environment

    def launch(
        self, mode: str, argv: list[str], *, cwd: Path, timeout: float, stdout_path: Path, handle: LaunchHandle
    ) -> Outcome:
        """The `Outcome` of `argv` run in `cwd` by the launcher of `mode`, logged to `stdout_path`, ended after
        `timeout` seconds.

        `container` or a name that is not a launcher mode raises `UnsupportedLauncherError` before anything is created
        or started. Nothing is probed: a missing isolation tool is the launcher's `FileNotFoundError`. Every process
        the launcher starts is attached to `handle` before any wait, so `handle.kill()` ends it and every process it
        started; a handle already killed ends it at once. The launcher's refusals and errors propagate.

        The process's environment is `environment` as it reads at the launch, with `TEMP_VARIABLES` both naming a temp
        folder of this launch alone. The folder is removed when the launch ends, however it ends, and one left behind
        by a process that died while launching is removed by a later launch once no process of it lives. A folder that
        cannot be removed raises nothing; one that cannot be made raises its `OSError` and nothing is started.
        """
        launcher = self._launchers.spawning(mode)

        def attach(process: subprocess.Popen[bytes]) -> None:
            handle.attach(GroupKill(self._processes, process))

        with self._temps.hold() as temp:
            return launcher(
                argv,
                cwd=cwd,
                timeout=timeout,
                stdout_path=stdout_path,
                on_spawn=attach,
                env={**self._environment, **dict.fromkeys(TEMP_VARIABLES, str(temp.path))},
                pass_fds=(temp.lock_fd,),
            )
