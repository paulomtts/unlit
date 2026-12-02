from pathlib import Path

from unlit.modules.runstore.application.logic.events import check_events_request, events_payload
from unlit.modules.runstore.application.ports.events_reader import EventsReader
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders


class EventsService:
    def __init__(self, reader: EventsReader, folders: RepoFolders) -> None:
        self._reader = reader
        self._folders = folders

    def events(
        self,
        run_id: str | None,
        escalations: bool,
        project: Path | None,
        after_seq: int | None,
        limit: int | None,
        tail: int | None,
        before_seq: int | None,
    ) -> dict[str, object]:
        """The `events` payload: `run_id`'s events in one window, or with `escalations` every run's escalations (or the
        folder `project` names), and the machine-wide `head`.

        `check_events_request`'s `CliError` is raised before anything is asked. With `escalations`, `project` is located
        (`~` expanded, made absolute, symlinks and `..` collapsed) and read whether or not a folder is there. Otherwise
        no folder is asked: a run is found by id alone.
        """
        check_events_request(run_id, escalations, project, after_seq, limit, tail, before_seq)
        if escalations:
            located = None if project is None else self._folders.locate(project)[0]
            return events_payload(self._reader.read_escalations(located, after_seq, limit))
        return events_payload(self._reader.read_run(run_id, after_seq, limit, tail, before_seq))
