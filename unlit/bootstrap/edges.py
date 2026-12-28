import os
import sys
import time
from dataclasses import dataclass

from unlit.bootstrap.settings import Settings
from unlit.infra.child_processes import ChildProcesses
from unlit.infra.clock import SystemClock
from unlit.infra.file_lock import FlockFiles
from unlit.infra.files import LocalFiles
from unlit.infra.held_folders import HeldFolders
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.infra.user_scopes import UserScopes
from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.fork_detacher import ForkDetacher
from unlit.modules.harness.adapters.interpreter_reexec import InterpreterReexec
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.adapters.launchers import Launchers
from unlit.modules.harness.adapters.local_process_launcher import LocalProcessLauncher
from unlit.modules.harness.adapters.subprocess_probe_runner import SubprocessProbeRunner
from unlit.modules.harness.application.ports.detacher import Detacher
from unlit.modules.harness.application.ports.probe_runner import ProbeRunner
from unlit.modules.harness.application.ports.process_launcher import ProcessLauncher
from unlit.modules.harness.application.ports.reexec import Reexec
from unlit.modules.harness.domain.launcher_form import LauncherForm
from unlit.modules.runstore.adapters.sleeping_polls import SleepingPolls
from unlit.modules.runstore.application.ports.polls import Polls
from unlit.modules.runstore.application.ports.processes import Processes
from unlit.modules.workflow.adapters.git_cli import GitCli
from unlit.modules.workflow.adapters.subprocess_command_runner import SubprocessCommandRunner
from unlit.modules.workflow.adapters.system_sleeper import SystemSleeper
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.sleeper import Sleeper

STDOUT = 1
"""The descriptor a followed stream is printed to."""


@dataclass(frozen=True)
class Edges:
    """The twelve ports through which `unlit` meets the world outside the process, one object each.

    `build_app` builds every module over these and builds none of them itself. `dataclasses.replace` swaps one.
    """

    clock: Clock
    ids: IdSource
    sleeper: Sleeper
    logs_polls: Polls
    watch_polls: Polls
    git: GitPort
    commands: CommandRunner
    launcher: ProcessLauncher
    probes: ProbeRunner
    detacher: Detacher
    processes: Processes
    reexec: Reexec


def real_edges(settings: Settings) -> Edges:
    """The production adapter of every edge, each a new instance; agent temp folders are held under `data_dir/tmp`."""
    child_processes = ChildProcesses()
    direct = DirectLauncher(child_processes, time.monotonic)
    launchers = Launchers(
        direct,
        IsolatingLauncher(direct, LauncherForm.of("bwrap")),
        IsolatingLauncher(direct, LauncherForm.of("unshare")),
    )
    temps = HeldFolders(settings.data_dir / "tmp", FlockFiles())
    return Edges(
        clock=SystemClock(),
        ids=RandomIds(),
        sleeper=SystemSleeper(),
        logs_polls=SleepingPolls(output=STDOUT),
        watch_polls=SleepingPolls(output=STDOUT),
        git=GitCli(),
        commands=SubprocessCommandRunner(ChildProcesses(), dict(os.environ), LocalFiles()),
        launcher=LocalProcessLauncher(launchers, child_processes, temps, os.environ),
        probes=SubprocessProbeRunner(child_processes),
        detacher=ForkDetacher(leave_scope=UserScopes().give_own),
        processes=LocalProcesses(),
        reexec=InterpreterReexec(sys.executable),
    )
