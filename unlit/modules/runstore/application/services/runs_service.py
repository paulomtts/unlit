from pathlib import Path

from unlit.modules.runstore.application.logic.runs import runs_payload
from unlit.modules.runstore.application.ports.runs_reader import RunsReader
from unlit.modules.runstore.application.services.repo_read_service import RepoReadService
from unlit.modules.runstore.domain.errors import CliError


class RunsService(RepoReadService[RunsReader]):
    def runs(self, repo_dir: Path, all_projects: bool, limit: int | None, before: str | None) -> dict[str, object]:
        """The `runs` payload: `repo_dir`'s runs, or every project's with `all_projects`, newest first.

        A `limit` below 1, then a `before` without a `limit`, raise `CliError` before anything is asked. With
        `all_projects`, `repo_dir` is never resolved; otherwise it is, and `RepoDirError` is raised before anything is
        read when it is no folder. Every lease is judged live by one `now` on this host, its pid probed only when the
        lease is this host's. An empty listing is an empty list.
        """
        if limit is not None and limit < 1:
            raise CliError(f"--limit must be at least 1, got {limit}")
        if before is not None and limit is None:
            raise CliError("--before requires --limit")
        project = None if all_projects else self._root(repo_dir)
        return runs_payload(self._reader.read(project, limit, before, self._liveness()))
