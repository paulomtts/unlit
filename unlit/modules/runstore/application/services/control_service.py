from pathlib import Path
from typing import get_args

from unlit.kernel.stop import Command
from unlit.modules.runstore.application.ports.control_requests import ControlRequests
from unlit.modules.runstore.application.services.repo_read_service import RepoReadService
from unlit.modules.runstore.domain.errors import RefusedValueError
from unlit.modules.runstore.domain.published import ControlRecord

_COMMANDS: tuple[str, ...] = get_args(Command)


class ControlService(RepoReadService[ControlRequests]):
    def request(self, run_id: str, command: str, repo_dir: Path) -> ControlRecord:
        """Record `command` for the process that holds the run `run_id`, as the repository `repo_dir` (as typed) asks.

        A `command` other than `pause` or `cancel` raises `RefusedValueError` before anything is located, read or written; a
        `repo_dir` that is no folder raises `RepoDirError` before the clock is read. The clock is read once: that `now`
        judges the lease on this host, its pid probed only for a lease of this host, and stamps the request. The store's
        answer is returned and its refusals raised as they are.
        """
        if command not in _COMMANDS:
            raise RefusedValueError(
                "ValueError", f"unknown control command {command!r}; expected one of {', '.join(_COMMANDS)}"
            )
        root = self._root(repo_dir)
        now = self._clock.now()
        return self._reader.request(run_id, command, root, now, self._liveness(now))
