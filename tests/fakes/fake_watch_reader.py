from collections.abc import Iterable, Mapping
from pathlib import Path

from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart


class FakeWatchReader:
    """`WatchReader`. `start` answers `start_read`, or raises `start_raises`. `check_run` and `read` raise `raises` when
    given, then `UnknownRunError(run_id, None)` for a `run_id` in `unknown`; `read` answers `rows` narrowed as
    `DbWatchReader` narrows them: by `run_id`, by the project id `projects` maps the path to as given (a path it does not
    map reads no row), and above `after_seq`. Each `poll` answers the next of `polls`, raising it when it is an
    exception, and once they are used up `WatchPoll(project_id, ())`. Every call is kept in `calls`; every answer is a
    plain attribute a test may change between calls."""

    def __init__(
        self,
        start: WatchStart = WatchStart(0, None),
        rows: Iterable[EventRow] = (),
        polls: Iterable[WatchPoll | BaseException] = (),
        *,
        projects: Mapping[Path, int] | None = None,
        unknown: Iterable[str] = (),
        raises: BaseException | None = None,
        start_raises: BaseException | None = None,
    ) -> None:
        self.start_read = start
        self.rows = list(rows)
        self.polls = list(polls)
        self.projects = dict(projects or {})
        self.unknown = set(unknown)
        self.raises = raises
        self.start_raises = start_raises
        self.calls: list[tuple[object, ...]] = []

    def start(self) -> WatchStart:
        self.calls.append(("start",))
        if self.start_raises is not None:
            raise self.start_raises
        return self.start_read

    def check_run(self, run_id: str) -> None:
        self.calls.append(("check_run", run_id))
        self._check(run_id)

    def read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]:
        self.calls.append(("read", run_id, project, after_seq))
        self._check(run_id)
        if project is not None and project not in self.projects:
            return ()
        project_id = None if project is None else self.projects[project]
        return tuple(
            row for row in self.rows
            if row.seq > after_seq and run_id in (None, row.run_id) and project_id in (None, row.project_id)
        )

    def poll(self, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None) -> WatchPoll:
        self.calls.append(("poll", after_seq, run_id, project, project_id))
        if not self.polls:
            return WatchPoll(project_id, ())
        answer = self.polls.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    def _check(self, run_id: str | None) -> None:
        if self.raises is not None:
            raise self.raises
        if run_id is not None and run_id in self.unknown:
            raise UnknownRunError(run_id, None)
