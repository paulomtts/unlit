import re
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from unlit.infra.child_processes import ChildProcesses

CALL_TIMEOUT = 5.0
"""Seconds the call to the user's service manager may take."""

MOVE_READS = 100
"""How many times the process's control group is read while the manager moves it."""

MOVE_PAUSE = 0.02
"""Seconds between two of those reads."""

_MANAGER = ("org.freedesktop.systemd1", "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager")

_LOGIN_SCOPE = re.compile(r"/user-\d+\.slice/session-[^/]+\.scope$")


def _control_group(pid: int) -> str:
    return Path(f"/proc/{pid}/cgroup").read_text(encoding="utf-8")


class UserScopes:
    """The scopes of the user's systemd manager: groups of processes that systemd ends together."""

    def __init__(
        self,
        run: Callable[..., int] | None = None,
        control_group: Callable[[int], str] = _control_group,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._run = ChildProcesses().run_silently if run is None else run
        self._control_group = control_group
        self._sleep = sleep

    def give_own(self, pid: int) -> str | None:
        """Move the process `pid` into a new scope of its own, `unlit-run-<pid>.scope`, so that ending the scope it was
        in leaves it running, and wait until it is there.

        `None` once it is moved, and when there is nothing to leave: a machine without control groups or `busctl`, a
        process in the root group, or one in a login session's own scope (`session-<n>.scope`), which outlives the login
        where the user's manager may not. Else why the process
        may still be in its old scope; it is left running. Nothing is raised for a manager that refuses, cannot be
        reached or does not answer. A process that `pid` starts after the move is in the new scope; one it started
        before is not.
        """
        try:
            group = self._control_group(pid).strip()
        except OSError:
            return None
        if group.endswith("::/") or _LOGIN_SCOPE.search(group):
            return None
        scope = f"unlit-run-{pid}.scope"
        argv = [
            "busctl", "--user", "call", *_MANAGER, "StartTransientUnit", "ssa(sv)a(sa(sv))", scope, "fail",
            "2", "PIDs", "au", "1", str(pid), "CollectMode", "s", "inactive-or-failed", "0",
        ]
        try:
            code = self._run(argv, timeout=CALL_TIMEOUT)
        except FileNotFoundError:
            return None
        except (OSError, subprocess.SubprocessError) as error:
            return f"systemd could not be asked for a scope: {error}"
        if code != 0:
            return f"systemd gave no scope: busctl ended with exit code {code}"
        for _ in range(MOVE_READS):
            try:
                if self._control_group(pid).rstrip().endswith(f"/{scope}"):
                    return None
            except OSError as error:
                return f"the control group of process {pid} could not be read: {error}"
            self._sleep(MOVE_PAUSE)
        return f"systemd did not move process {pid} into {scope}"
