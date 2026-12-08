from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.comment_row import CommentRow
from unlit.modules.runstore.domain.errors import JournalError, RefusedValueError
from unlit.modules.runstore.domain.lease_row import LeaseRow


class DbRunReads:
    """`RunReads` over the run database, each read inside one `RunsDatabase.reading()` snapshot."""

    def __init__(
        self,
        *,
        database: RunsDatabase,
        projects: DbProjects,
        leases: DbLeases,
        events: DbEvents,
        checkpoints: DbCheckpoints,
        outbox: DbOutbox,
        queries: RunQueries,
        replay: RunReplay,
    ) -> None:
        self._database = database
        self._projects = projects
        self._leases = leases
        self._events = events
        self._checkpoints = checkpoints
        self._outbox = outbox
        self._queries = queries
        self._replay = replay

    def load_run(self, root: Path, run_id: str) -> Mapping[str, Any] | None:
        """The run of `root`'s project, dumped as JSON, or `None`."""
        with self._database.reading() as connection:
            project = self._projects.lookup(root, connection=connection)
            if project is None or self._queries.run_project_id(run_id, connection=connection) != project:
                return None
            run = self._queries.load_run(run_id, connection=connection)
        return None if run is None else run.model_dump(mode="json")

    def recorded_run(self, run_id: str) -> Mapping[str, Any]:
        """The replay of `run_id`'s node events, dumped as JSON; `JournalError` when there is none."""
        with self._database.reading() as connection:
            lines = self._events.run_lines(run_id, connection=connection)
        if not lines:
            raise JournalError(f"run {run_id!r} has no events")
        with RefusedValueError.raising():
            return self._replay.replay(lines).model_dump(mode="json")

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> Checkpoint | None:
        """The newest open checkpoint of `card_id` under `workflow`."""
        with self._database.reading() as connection:
            return self._checkpoints.latest_open_checkpoint(card_id, workflow, connection=connection)

    def latest_run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        """`run_id`'s newest checkpoint of `card_id`, of reason `turn` only with `turn_only`, or `None`."""
        with self._database.reading() as connection:
            if turn_only:
                return self._checkpoints.latest_turn_checkpoint(run_id, card_id, connection=connection)
            return self._checkpoints.latest_checkpoint(run_id, card_id, connection=connection)

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        """The `(card, workflow)` pairs `run_id` saved checkpoints under."""
        with self._database.reading() as connection:
            return self._checkpoints.checkpoint_cards(run_id, connection=connection)

    def live_claim(
        self, root: Path, keys: Sequence[str], excluding: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> tuple[str, LeaseRow] | None:
        """The first live conflict of `keys` in `root`'s project, or `None`; an unknown project reads nothing more."""
        with self._database.reading() as connection:
            project = self._projects.lookup(root, connection=connection)
        if project is None:
            return None
        with RefusedValueError.raising():
            conflicts = self._leases.claim_conflicts(keys, project_id=project, is_live=is_live, run_id=excluding)
        return conflicts[0] if conflicts else None

    def live_lease(self, run_id: str, is_live: Callable[[LeaseRow], bool]) -> LeaseRow | None:
        """`run_id`'s lease row when live, else `None`."""
        with self._database.reading() as connection:
            row = self._leases.read_lease(run_id, connection=connection)
        return row if row is not None and is_live(row) else None

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[CommentRow]:
        """The pending comments, read in one snapshot."""
        with self._database.reading() as connection:
            return self._outbox.pending_comments(run_id, card_ids, connection=connection)
