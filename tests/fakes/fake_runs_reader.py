from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_summary import RunSummary
from unlit.modules.runstore.domain.runs_read import RunsEntry, RunsRead


@dataclass(frozen=True)
class ListedRun:
    """One run the fake lists: `project` is the folder of its `projects` row, `None` when that row is gone."""

    summary: RunSummary
    project: Path | None
    lease: LeaseRow | None = None


class FakeRunsReader:
    """`RunsReader` over `runs`, listed in the order given (newest first).

    `project` keeps the runs of that folder (`None`: every run). `before` is a run id of that scope first (the page after
    it); a run id outside the scope raises the scoped `UnknownRunError`; otherwise it is an ISO 8601 timestamp (naive is
    UTC) keeping the runs started strictly before it, or else the cursor `UnknownRunError`. `limit` keeps the first
    runs. `is_live` is asked once per lease. Every call's `(project, limit, before)` is kept in `calls`. With `raises`,
    every read raises it.
    """

    def __init__(
        self,
        runs: Iterable[ListedRun] = (),
        *,
        as_of_seq: int = 0,
        store_id: str | None = None,
        raises: BaseException | None = None,
    ) -> None:
        self.runs = list(runs)
        self.as_of_seq = as_of_seq
        self.store_id = store_id
        self.raises = raises
        self.calls: list[tuple[Path | None, int | None, str | None]] = []

    def read(
        self, project: Path | None, limit: int | None, before: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> RunsRead:
        self.calls.append((project, limit, before))
        if self.raises is not None:
            raise self.raises
        scope = [run for run in self.runs if project is None or run.project == project]
        if before is not None:
            scope = self._after(scope, project, before)
        kept = scope if limit is None else scope[:limit]
        entries = tuple(RunsEntry(run.summary, run.lease, run.lease is not None and is_live(run.lease)) for run in kept)
        return RunsRead(as_of_seq=self.as_of_seq, store_id=self.store_id, entries=entries)

    def _after(self, scope: list[ListedRun], project: Path | None, before: str) -> list[ListedRun]:
        ids = [run.summary.id for run in scope]
        if before in ids:
            return scope[ids.index(before) + 1:]
        if any(run.summary.id == before for run in self.runs):
            raise UnknownRunError(before, project)
        try:
            instant = datetime.fromisoformat(before)
        except ValueError:
            raise UnknownRunError(before, None, cursor=True) from None
        instant = instant.replace(tzinfo=UTC) if instant.tzinfo is None else instant
        return [run for run in scope if run.summary.started_at is not None and run.summary.started_at < instant]
