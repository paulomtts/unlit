"""The call shape every launcher has."""

from pathlib import Path
from typing import Protocol

from unlit.modules.harness.domain.outcome import Outcome


class LauncherFn(Protocol):
    """A launcher: runs `argv` in `cwd`, logs to `stdout_path`, ends it after `timeout` seconds and reports an `Outcome`.

    A callable is a launcher by its signature alone; `isinstance` cannot check it.
    """

    def __call__(self, argv: list[str], *, cwd: Path, timeout: float, stdout_path: Path) -> Outcome: ...
