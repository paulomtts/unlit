from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runstore.application.ports.processes import Processes
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.domain.errors import RepoDirError
from unlit.modules.runstore.domain.lease_row import LeaseRow


class RepoFolderService[Reader]:
    """What the read commands share: a `Reader` port and the repository folder check."""

    def __init__(self, reader: Reader, folders: RepoFolders) -> None:
        self._reader = reader
        self._folders = folders

    def _root(self, given: Path) -> Path:
        resolved, is_folder = self._folders.locate(given)
        if not is_folder:
            raise RepoDirError(given, resolved)
        return resolved


class RepoReadService[Reader](RepoFolderService[Reader]):
    """What the read commands that tell a live run share: `RepoFolderService` and the liveness of a lease."""

    def __init__(self, reader: Reader, folders: RepoFolders, clock: Clock, processes: Processes) -> None:
        super().__init__(reader, folders)
        self._clock = clock
        self._processes = processes

    def _liveness(self, now: datetime | None = None) -> Callable[[LeaseRow], bool]:
        now = self._clock.now() if now is None else now
        here = self._processes.host()

        def is_live(lease: LeaseRow) -> bool:
            return lease.is_live(now=now, here=here, pid_alive=lease.host == here and self._processes.alive(lease.pid))

        return is_live
