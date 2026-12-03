from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.domain.errors import UnsupportedLauncherError
from unlit.modules.harness.domain.launcher import LauncherFn
from unlit.modules.harness.domain.launcher_form import SEAM_REASON, UNKNOWN_REASON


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
        if kind == "direct":
            return self._direct.run_direct
        if kind == "bwrap":
            return self._bwrap.run
        if kind == "unshare":
            return self._unshare.run
        if kind == "container":
            raise UnsupportedLauncherError(kind, reason=SEAM_REASON)
        raise UnsupportedLauncherError(kind, reason=UNKNOWN_REASON)
