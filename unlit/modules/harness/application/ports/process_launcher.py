from pathlib import Path
from typing import Protocol

from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.harness.domain.published import LaunchHandle


class ProcessLauncher(Protocol):
    def launch(
        self, mode: str, argv: list[str], *, cwd: Path, timeout: float, stdout_path: Path, handle: LaunchHandle
    ) -> Outcome:
        """The `Outcome` of `argv` run in `cwd` by the launcher of the launcher mode `mode`, logged to `stdout_path` and
        ended after `timeout` seconds. Every process it starts is attached to `handle` before any wait.

        `container` or a name that is not a launcher mode raises `UnsupportedLauncherError` before anything starts.
        Nothing is probed. The launcher's refusals propagate: an empty `argv` or a `timeout` that is not positive
        (`ValueError`), a `cwd` that is not a directory (`NotADirectoryError`), a missing executable
        (`FileNotFoundError`), any other `OSError` starting the process or creating the log.
        """
        ...
