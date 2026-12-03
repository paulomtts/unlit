import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.domain.errors import UnsupportedLauncherError
from unlit.modules.harness.domain.launcher import LauncherFn
from unlit.modules.harness.domain.launcher_form import SEAM_REASON, UNKNOWN_REASON
from unlit.modules.harness.domain.outcome import Outcome


class SpawningLauncherFn(Protocol):
    """A launcher that also takes `on_spawn`: when given, it is called once with the live process before any wait; if it
    raises, the process and everything it started are killed and the error propagates."""

    def __call__(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout: float,
        stdout_path: Path,
        on_spawn: Callable[[subprocess.Popen[bytes]], None] | None = None,
    ) -> Outcome: ...


class Launchers:
    """The launcher of each launcher mode: `direct`, `bwrap` and `unshare` run; `container` is named but not built."""

    def __init__(self, direct: DirectLauncher, bwrap: IsolatingLauncher, unshare: IsolatingLauncher) -> None:
        self._direct = direct
        self._bwrap = bwrap
        self._unshare = unshare

    def get(self, kind: str) -> LauncherFn:
        """The launcher of mode `kind`: the direct launcher's `run_direct` for `direct`, the `run` of the `bwrap` or
        `unshare` launcher given. `container` raises `UnsupportedLauncherError` with `SEAM_REASON`, any other name with
        `UNKNOWN_REASON`. Never probes and never starts anything."""
        return self.spawning(kind)

    def spawning(self, kind: str) -> SpawningLauncherFn:
        """The launcher `get(kind)` gives, typed with its `on_spawn` keyword; the same errors, raised before anything is
        probed or started."""
        if kind == "direct":
            return self._direct.run_direct
        if kind == "bwrap":
            return self._bwrap.run
        if kind == "unshare":
            return self._unshare.run
        if kind == "container":
            raise UnsupportedLauncherError(kind, reason=SEAM_REASON)
        raise UnsupportedLauncherError(kind, reason=UNKNOWN_REASON)
