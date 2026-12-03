from contextlib import AbstractContextManager
from pathlib import Path

from unlit.modules.harness.application.logic.detach_files import single_component
from unlit.modules.harness.application.ports.project_locks import ProjectLocks


class LockService:
    def __init__(self, locks: ProjectLocks) -> None:
        self._locks = locks

    def hold(self, repo_dir: Path, name: str, timeout: float | None) -> AbstractContextManager[None]:
        """A handle to the held project lock `name` of the repository at `repo_dir`, as `ProjectLocks.hold` gives it.
        `UnsafeNameError` before the port is asked when `name` is not one path component; otherwise the port's answer
        or error, unchanged."""
        single_component(name)
        return self._locks.hold(repo_dir, name, timeout)
