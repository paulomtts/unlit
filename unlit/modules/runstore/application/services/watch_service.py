from pathlib import Path

from unlit.modules.runstore.application.logic.watch import check_watch_request, watch_lines
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.ports.watch_reader import WatchReader


class WatchService:
    def __init__(self, reader: WatchReader, folders: RepoFolders) -> None:
        self._reader = reader
        self._folders = folders

    def show(
        self,
        run_id: str | None,
        all_runs: bool,
        project: Path | None,
        since: int | None,
        since_seq: int | None,
        from_now: bool,
    ) -> dict[str, object]:
        """The one-shot `watch` payload, `{"events": [...]}`: the selected events above `since_seq` (0 when `None`), in
        `gseq` order, keeping those whose per-run seq is above `since` (0 when `None`).

        `check_watch_request`'s `CliError` (with no `follow`) is raised before anything is asked. `project` is located
        (`~` expanded, made absolute, symlinks and `..` collapsed) and read whether or not a folder is there. A `run_id`
        the run database does not know raises `UnknownRunError`.
        """
        check_watch_request(run_id, all_runs, project, since, since_seq, from_now, False)
        rows = self._reader.read(run_id, self._located(project), since_seq or 0)
        return {"events": watch_lines(rows, since or 0)}

    def _located(self, project: Path | None) -> Path | None:
        return None if project is None else self._folders.locate(project)[0]
