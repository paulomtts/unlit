from collections.abc import Iterator
from pathlib import Path

from unlit.modules.runstore.application.logic.watch import check_watch_request, start_cursor, watch_hello, watch_lines
from unlit.modules.runstore.application.ports.polls import Polls
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.ports.watch_reader import WatchReader


class WatchService:
    def __init__(self, reader: WatchReader, folders: RepoFolders, polls: Polls, version: str, runs_dir: Path) -> None:
        self._reader = reader
        self._folders = folders
        self._polls = polls
        self._version = version
        self._runs_dir = runs_dir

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

    def follow(
        self,
        run_id: str | None,
        all_runs: bool,
        project: Path | None,
        since: int | None,
        since_seq: int | None,
        from_now: bool,
    ) -> tuple[dict[str, object], Iterator[dict[str, object]]]:
        """The hello line and the stream of the selected events.

        Refused, in this order, before the hello: `check_watch_request`'s `CliError` (with `follow`), before anything is
        asked; with a `run_id`, `UnknownRunError` from the run check; any error of the start read. The start read gives
        the head and store id the hello reports, and with `start_cursor` where the cursor starts. Nothing of the stream
        runs until it is iterated. The stream polls once at once (the backlog) unless `from_now`, then once after each
        `Polls.wait` that returns `True`, and stops with no further line when one returns `False`. One cursor spans every
        poll: each row a poll reads moves it, whether or not `since` (0 when `None`) lets it through, and the project id
        a poll found is kept for the next. A row that fails, or a failing poll, raises out of the iteration after the
        lines before it.
        """
        check_watch_request(run_id, all_runs, project, since, since_seq, from_now, True)
        located = self._located(project)
        if run_id is not None:
            self._reader.check_run(run_id)
        start = self._reader.start()
        start_gseq, reset = start_cursor(start.head, from_now, since_seq)
        hello = watch_hello(self._version, start, reset, self._runs_dir)
        return hello, self._stream(run_id, located, since or 0, start_gseq, not from_now)

    def _located(self, project: Path | None) -> Path | None:
        return None if project is None else self._folders.locate(project)[0]

    def _stream(self, run_id: str | None, project: Path | None, since: int, gseq: int, backlog: bool) -> Iterator[dict[str, object]]:
        project_id = None
        polling = backlog or self._polls.wait()
        while polling:
            read = self._reader.poll(gseq, run_id, project, project_id)
            project_id = read.project_id
            for row in read.rows:
                gseq = row.seq
                yield from watch_lines((row,), since)
            polling = self._polls.wait()
