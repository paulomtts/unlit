from collections.abc import Sequence
from pathlib import Path

from unlit.kernel.limits import LimitHit
from unlit.modules.harness.application.ports.process_launcher import ProcessLauncher
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.domain.errors import IsolationUnavailableError
from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.harness.domain.published import LaunchHandle


class LaunchService:
    def __init__(self, launcher: ProcessLauncher, isolation: IsolationService, limits: LimitService) -> None:
        self._launcher = launcher
        self._isolation = isolation
        self._limits = limits

    def launch(
        self,
        mode: str,
        argv: Sequence[str],
        *,
        cwd: Path,
        timeout: float,
        stdout_path: Path,
        handle: LaunchHandle,
    ) -> tuple[Outcome, LimitHit | None]:
        """The launcher's `Outcome` of `argv` under `mode`, and the usage-limit hit its log reports.

        For `bwrap` or `unshare`, the mode is probed first (at most once per mode on the isolation service): a failed
        probe raises `IsolationUnavailableError(mode, reason)` and nothing is launched. `direct` probes nothing; any
        other mode reaches the launcher unprobed, which raises `UnsupportedLauncherError` before anything starts.
        `argv` reaches the launcher as a list, `handle` as it is. The limit is read from `outcome.stdout_path` only
        when the process exited non-zero; after a clean exit or a timeout it is `None` and the log is not read. The
        launcher's errors propagate.
        """
        if mode in ("bwrap", "unshare"):
            reason = self._isolation.probe(mode)
            if reason is not None:
                raise IsolationUnavailableError(mode, reason)
        outcome = self._launcher.launch(
            mode, list(argv), cwd=cwd, timeout=timeout, stdout_path=stdout_path, handle=handle
        )
        if outcome.exit_code is None or outcome.exit_code == 0:
            return outcome, None
        return outcome, self._limits.read_limit(outcome.stdout_path)
