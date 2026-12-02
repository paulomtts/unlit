from pathlib import Path

from unlit.modules.runstore.application.logic.status import status_payload
from unlit.modules.runstore.application.ports.status_reader import StatusReader
from unlit.modules.runstore.application.services.repo_read_service import RepoReadService
from unlit.modules.runstore.domain.errors import UnknownRunError


class StatusService(RepoReadService[StatusReader]):
    def status(self, run_id: str | None, repo_dir: Path | None) -> dict[str, object]:
        """The status payload of `run_id`, or of `repo_dir`'s most recent run.

        A `run_id` with no `repo_dir` is looked up across every project and no folder is resolved. Otherwise `repo_dir`
        (the current folder when `None`) is resolved first, and `RepoDirError` raised before anything is read when it is
        no folder. A lease is live by the clock's `now` on this host, its pid probed only when the lease is this host's.
        No run to default to, or a run the read did not find, raises `UnknownRunError`.
        """
        root = None if run_id is not None and repo_dir is None else self._root(repo_dir or Path("."))
        read = self._reader.read(run_id, root, self._liveness())
        if read.run_id is None:
            raise UnknownRunError(None, root)
        if read.tree is None:
            raise UnknownRunError(read.run_id, root)
        return status_payload(read)
