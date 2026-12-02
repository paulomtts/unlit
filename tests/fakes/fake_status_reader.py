from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead


@dataclass(frozen=True)
class StoredRun:
    """One run the fake holds: `project` is the folder of its `projects` row, `None` when that row is gone."""

    run_id: str
    project: Path | None
    tree: dict[str, object]
    lease: LeaseRow | None = None
    claims: tuple[str, ...] = ()
    requests: tuple[ControlRow, ...] = ()
    events: EventCheck = EventCheck("no_events")


class FakeStatusReader:
    """`StatusReader` over `runs`; a project's most recent run is the last of its runs given. With `raises`, every
    read raises it."""

    def __init__(
        self,
        runs: Iterable[StoredRun] = (),
        *,
        as_of_seq: int = 0,
        store_id: str | None = None,
        raises: BaseException | None = None,
    ) -> None:
        self.runs = list(runs)
        self.as_of_seq = as_of_seq
        self.store_id = store_id
        self.raises = raises

    def read(self, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]) -> StatusRead:
        if self.raises is not None:
            raise self.raises
        wanted = run_id
        if wanted is None:
            own = [run.run_id for run in self.runs if project is not None and run.project == project]
            if not own:
                return StatusRead(as_of_seq=self.as_of_seq, store_id=self.store_id, run_id=None, tree=None)
            wanted = own[-1]
        found = next(
            (run for run in self.runs if run.run_id == wanted and (project is None or run.project == project)), None
        )
        if found is None:
            return StatusRead(as_of_seq=self.as_of_seq, store_id=self.store_id, run_id=wanted, tree=None)
        live = found.lease is not None and is_live(found.lease)
        return StatusRead(
            as_of_seq=self.as_of_seq,
            store_id=self.store_id,
            run_id=wanted,
            tree=found.tree,
            lease=found.lease,
            live=live,
            claims=found.claims if live else (),
            requests=found.requests,
            events=EventCheck("live") if live else found.events,
        )
