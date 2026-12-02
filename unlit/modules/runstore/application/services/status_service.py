from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runstore.application.logic.status import status_payload
from unlit.modules.runstore.application.ports.processes import Processes
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.ports.status_reader import StatusReader
from unlit.modules.runstore.domain.errors import RepoDirError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import LeaseRow


class StatusService:
    def __init__(self, reader: StatusReader, folders: RepoFolders, clock: Clock, processes: Processes) -> None:
        self._reader = reader
        self._folders = folders
        self._clock = clock
        self._processes = processes

    def status(self, run_id: str | None, repo_dir: Path | None) -> dict[str, object]:
        """The status payload of `run_id`, or of `repo_dir`'s most recent run.

        A `run_id` with no `repo_dir` is looked up across every project and no folder is resolved. Otherwise `repo_dir`
        (the current folder when `None`) is resolved first, and `RepoDirError` raised before anything is read when it is
        no folder. A lease is live by the clock's `now` on this host, its pid probed only when the lease is this host's.
        No run to default to, or a run the read did not find, raises `UnknownRunError`.
        """
        root = None if run_id is not None and repo_dir is None else self._root(repo_dir or Path("."))
        now, here = self._clock.now(), self._processes.host()

        def is_live(lease: LeaseRow) -> bool:
            return lease.is_live(now=now, here=here, pid_alive=lease.host == here and self._processes.alive(lease.pid))

        read = self._reader.read(run_id, root, is_live)
        if read.run_id is None:
            raise UnknownRunError(None, root)
        if read.tree is None:
            raise UnknownRunError(read.run_id, root)
        return status_payload(read)

    def _root(self, given: Path) -> Path:
        resolved, is_folder = self._folders.locate(given)
        if not is_folder:
            raise RepoDirError(given, resolved)
        return resolved
