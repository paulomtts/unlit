import logging
import os
import queue
import sqlite3
import threading
import weakref
from collections.abc import Callable, Iterable, Iterator, Mapping
from concurrent.futures import Future
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from unlit.infra.sql.client import SqliteClient
from unlit.infra.sql.transactions import immediate, is_busy, read_snapshot
from unlit.kernel.logic.iso import iso
from unlit.kernel.time import Clock
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor
from unlit.modules.runstore.domain.comment_row import CommentRow
from unlit.modules.runstore.domain.errors import (
    ClaimHeldError,
    JournalError,
    LeaseHeldError,
    LeaseLostError,
    ProjectionDivergedError,
)
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import NOTICE_KINDS, EventKind, JournalLine
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow, LeaseTake
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, PhaseRun, Run, StoryRun, SubtaskRun

WRITER_BUSY_TIMEOUT_SECONDS = 0.25
"""How long one `BEGIN IMMEDIATE` of the writer connection waits inside SQLite for another connection's lock; far below
`RETRY_DEADLINE_SECONDS` and the lease stale window, so `BusyRetry`'s tries and pauses do the waiting."""

_CLOSED = "Cannot operate on a closed database."
"""The message of the `sqlite3.ProgrammingError` a closed store raises, as a closed `sqlite3.Connection` words it."""

_FORKED = "this Store was inherited across a fork; the child process must open a Store of its own"
"""The message of the `sqlite3.ProgrammingError` a store inherited by a forked child raises."""

_log = logging.getLogger(__name__)


@dataclass
class _Job:
    """One write: `body(connection)` inside a transaction, then `after_commit`.

    The job runs alone, in a transaction of its own, unless it `batches`: then it may share one transaction with the
    jobs that batch and wait directly behind it in the queue, inside a savepoint of its own. `future` carries the body's
    return value, or whatever the body, the retry or `after_commit` raised, to the thread that submitted the job.
    """

    body: Callable[[sqlite3.Connection], Any]
    operation: str
    fenced: bool
    after_commit: Callable[[], object] | None
    coalesce: bool = False
    future: Future = field(default_factory=Future)

    @property
    def batches(self) -> bool:
        """Whether the job may share a transaction: `coalesce` and no `after_commit`, so `after_commit` still runs
        before the next job starts."""
        return self.coalesce and self.after_commit is None


class DbRunStore:
    """Every write to a run's rows in the run database, as a job on one writer thread, under the lease fence.

    Every write is one job on the store's single writer thread, run in the order it was submitted, inside a
    `BEGIN IMMEDIATE` transaction that is re-run from its start while SQLite is busy. Jobs that may batch and wait in
    the queue together share one transaction, each inside a savepoint of its own, so one that raises fails only its own
    caller. The calling thread blocks until its job's transaction has committed or given up and gets the job's result
    or exception. Once a token is bound,
    every fenced job first checks, inside its transaction, that the token still holds the run's lease. Reads run on the
    calling thread, on a separate read-only connection: they see only committed rows and never wait for a write. A
    store inherited by a forked child process is inert: every write and read raises `sqlite3.ProgrammingError`, and
    `close` touches neither connection, so the child opens a store of its own.

    Each `record_*` but `record_notice` records one node of the run's tree as one fenced job that never batches: one
    live event of the node's kind, numbered one past the run's highest `run_seq` and stamped with the clock read inside
    the job, and the node's row, committed together; it returns the committed event as a journal line. A busy re-run
    reads the clock again and returns the committed attempt's line. Whatever the event insert or the row write raises
    reaches the caller unchanged, with neither committed and no `run_seq` spent. `record_notice` records no node: its
    one fenced job inserts one live event of a notice kind, numbered and stamped the same way, and writes no row.
    Nothing is written or read outside the database.

    Checkpoints and queued board comments are rows only. `save_checkpoint` and the three comment writers are each one
    fenced job that never batches and writes no event, so no `run_seq` is spent; whatever the row write raises reaches
    the caller with nothing committed. Their readers run on the calling thread on the read connection, as `read` does:
    they never wait for a job, never start the writer, and from inside a job see only what was committed.

    The lease methods write this run's `run_leases`, `run_claims` and `run_controls` rows through `DbLeases`, each as one
    job, unfenced but for `replace_claims`, the one fenced lease method, which writes no event. Every one but
    `take_lease` and `replace_claims` touches only rows whose token matches: any other token is a silent no-op.
    `take_lease` and `mark_control_handled` insert their live event in the same transaction; it spends a `run_seq` and
    is no node line. `beat`, `close_window` and `set_lease_holder` may share a transaction with each other.
    `pending_controls` reads on the read connection.

    `load_run` and `replay_events` read any run, this store's or another's, on the calling thread and the read
    connection, as the checkpoint readers do: they never wait for a job, never start the writer, and write nothing, in
    the database or beside it.

    `rebuild_from_events` replaces a run's five tree tables with the tree its node events replay to, as one fenced job
    that never batches: the events read, the check for projection values no event recorded, the delete and every row
    write share its one transaction, and every row it writes carries this store's `project_id`. The row-only tables and
    `events` are never touched, and no `run_seq` is spent.
    """

    def __init__(
        self,
        client: SqliteClient,
        database: RunsDatabase,
        leases: DbLeases,
        events: DbEvents,
        rows: DbRunRows,
        checkpoints: DbCheckpoints,
        outbox: DbOutbox,
        queries: RunQueries,
        replay: RunReplay,
        clock: Clock,
        retry: BusyRetry,
        run_id: str,
        project_id: int,
    ) -> None:
        self._client = client
        self._database = database
        self._leases = leases
        self._events = events
        self._rows = rows
        self._checkpoints = checkpoints
        self._outbox = outbox
        self._queries = queries
        self._replay = replay
        self._clock = clock
        self._retry = retry
        self._run_id = run_id
        self._project_id = project_id
        self._token: str | None = None
        self._jobs: queue.SimpleQueue[_Job | None] = queue.SimpleQueue()
        self._writer: threading.Thread | None = None
        self._state_lock = threading.Lock()
        self._closed = False
        self._busy_timeout_set = False
        self._reader: sqlite3.Connection | None = None
        self._reader_lock = threading.Lock()
        self._forked = False
        _STORES.add(self)

    @classmethod
    def open(
        cls,
        client: SqliteClient,
        database: RunsDatabase,
        projects: DbProjects,
        leases: DbLeases,
        events: DbEvents,
        rows: DbRunRows,
        checkpoints: DbCheckpoints,
        outbox: DbOutbox,
        queries: RunQueries,
        replay: RunReplay,
        clock: Clock,
        retry: BusyRetry,
        repo_dir: Path,
        run_id: str,
        now: datetime,
    ) -> "DbRunStore":
        """A store of `run_id` bound to `repo_dir`'s `projects` row, inserted with `now` when there is none.

        `client` and `database` name the same file, and `projects`, `leases`, `events`, `rows`, `checkpoints`, `outbox`
        and `queries` work over `client`; `replay` folds a run's journal lines; `clock` stamps every recorded event. The
        file is created, stamped and given a store id first; a file stamped by a newer `unlit` raises `StoreSchemaError`
        with its bytes unchanged. The row is committed before the store exists, so every run of one project shares one
        id, and spellings of one folder share one row. No connection is left open, whatever happens, and nothing is
        created beside the database file.
        """
        database.open_db().close()
        try:
            with client.connect() as connection:
                project_id = projects.register(repo_dir, now)
                connection.commit()
        finally:
            client.close()
        return cls(
            client, database, leases, events, rows, checkpoints, outbox, queries, replay, clock, retry, run_id, project_id
        )

    @property
    def project_id(self) -> int:
        """The `projects.id` every row this store writes carries."""
        return self._project_id

    @property
    def run_id(self) -> str:
        """The run every fenced write of this store is about."""
        return self._run_id

    @property
    def read_connection(self) -> sqlite3.Connection:
        """The read-only connection every read uses, opened on first use and the same object afterwards.

        On the store's file, never written through and never used by a job; usable from any thread. Raises
        `sqlite3.ProgrammingError` once `close` has begun, or on a store inherited across a fork.
        """
        with self._reader_lock:
            return self._open_reader()

    @property
    def waiting(self) -> int:
        """How many submitted jobs the writer has not taken yet, the stop a pending `close` enqueued included."""
        return self._jobs.qsize()

    def submit[T](
        self,
        body: Callable[[sqlite3.Connection], T],
        *,
        operation: str,
        fenced: bool = False,
        after_commit: Callable[[], object] | None = None,
        coalesce: bool = False,
    ) -> T:
        """Run `body` as one job on the writer thread and return what it returned.

        Blocks until the job is done; jobs run in the order they were submitted. `body` gets the writing connection
        inside a `BEGIN IMMEDIATE` transaction, under the lease fence when `fenced`, and the whole attempt re-runs from
        `BEGIN` while SQLite is busy (`operation` names the write). With `coalesce` and no `after_commit`, the job may
        share its transaction with the coalesced jobs waiting directly behind it, inside a savepoint of its own: a raise
        then undoes only this job's writes, and this call returns once the shared transaction has committed.
        `after_commit` runs on the writer thread after the commit and before the next job, and is neither retried nor
        rolled back. Whatever the body, the retry or `after_commit` raised is raised here as the same object. The first
        call starts the writer. Raises `RuntimeError` on the writer thread itself and `sqlite3.ProgrammingError` once
        `close` has begun or on a store inherited across a fork.
        """
        if threading.current_thread() is self._writer:
            raise RuntimeError(
                f"{operation}: a Store write was submitted from inside a job on the writer thread, which would wait on"
                " itself forever"
            )
        job = _Job(body, operation, fenced, after_commit, coalesce)
        with self._state_lock:
            if self._closed:
                raise sqlite3.ProgrammingError(_FORKED if self._forked else _CLOSED)
            if self._writer is None:
                self._writer = threading.Thread(
                    target=self._drain, name=f"unlit-store-writer-{self._run_id}", daemon=True
                )
                self._writer.start()
            self._jobs.put(job)
        return job.future.result()

    def read[T](self, query: Callable[[sqlite3.Connection], T]) -> T:
        """`query(read_connection)`, run on the calling thread inside one `read_snapshot`.

        Reads are serialised among themselves by a lock no write takes, so a read never waits for a job and sees only
        committed rows; every statement of `query` sees the one state that was committed at its first read, whatever a
        job commits meanwhile. Raises as `read_connection` does.
        """
        with self._reader_lock:
            with read_snapshot(self._open_reader()) as connection:
                return query(connection)

    def bind_lease(self, token: str | None) -> None:
        """Fence this store's fenced writes to `token`, or stop fencing with `None`.

        Every fenced job reads the token bound when it runs.
        """
        self._token = token

    def close(self) -> None:
        """Let every job already submitted finish, stop and join the writer, then close the read connection.

        The writer thread closes the writing connection before it ends. Works whether or not the writer was ever
        started; a second call, or a call on a store inherited across a fork, returns at once. Called from inside a job
        it raises `RuntimeError` and the store stays open. Afterwards every write and read raises
        `sqlite3.ProgrammingError`.
        """
        if threading.current_thread() is self._writer:
            raise RuntimeError(
                "close() was called from inside a job on the writer thread, which would wait on itself forever"
            )
        with self._state_lock:
            if self._closed:
                return
            self._closed = True
            writer = self._writer
            if writer is not None:
                self._jobs.put(None)
        if writer is not None:
            writer.join()
        with self._reader_lock:
            if self._reader is not None:
                self._reader.close()

    def inherit_across_fork(self) -> None:
        """In a forked child, leave this store inert; a closed store is left as it is.

        The job queue, the writer handle and both locks are replaced, so nothing waits on a thread that did not survive
        the fork or on a lock one of the parent's threads held. The store then counts as closed, as an inherited one:
        every write and read raises `sqlite3.ProgrammingError` naming the fork, and `close` returns without touching
        either connection, which belong to the parent.
        """
        if self._closed:
            return
        self._jobs = queue.SimpleQueue()
        self._writer = None
        self._state_lock = threading.Lock()
        self._reader_lock = threading.Lock()
        self._forked = True
        self._closed = True

    def record_run(self, run: Run) -> JournalLine:
        """Record `run`: a `run_upsert` event whose payload is `run` without its `stories`, and the run's `runs` row.

        `run.id` must be this store's `run_id`: another raises `ValueError` and nothing is committed. Raises as `submit`
        does, `LeaseLostError` once the bound token lost the lease.
        """
        payload = run.model_dump(mode="json", exclude={"stories"})

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event("run_upsert", payload)
            if run.id != self._run_id:
                raise ValueError(
                    f"store is bound to run {self._run_id!r} but was handed run {run.id!r}: the row is keyed by the"
                    " store's id while the journal payload keeps the model's, so the two stores would disagree about"
                    " which run this is"
                )
            self._rows.write_run(project_id=self._project_id, run_id=self._run_id, run=run)
            return event.journal_line()

        return self.submit(job, operation="record_run", fenced=True)

    def record_story(self, story: StoryRun) -> JournalLine:
        """Record `story`: a `story_upsert` event at `story.card_id` whose payload is `story` without its `subtasks`,
        and its `stories` row. Raises as `submit` does, `LeaseLostError` once the bound token lost the lease."""
        payload = story.model_dump(mode="json", exclude={"subtasks"})

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event("story_upsert", payload, story_id=story.card_id)
            self._rows.write_story(project_id=self._project_id, run_id=self._run_id, story=story)
            return event.journal_line()

        return self.submit(job, operation="record_story", fenced=True)

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> JournalLine:
        """Record `subtask` of `story_id`: a `subtask_upsert` event at `(story_id, subtask.card_id)` whose payload is
        `subtask` without its `phases`, and its `subtasks` row. Raises as `submit` does, `LeaseLostError` once the bound
        token lost the lease."""
        payload = subtask.model_dump(mode="json", exclude={"phases"})

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event("subtask_upsert", payload, story_id=story_id, card_id=subtask.card_id)
            self._rows.write_subtask(project_id=self._project_id, run_id=self._run_id, story_id=story_id, subtask=subtask)
            return event.journal_line()

        return self.submit(job, operation="record_subtask", fenced=True)

    def record_phase(self, story_id: str, card_id: str, phase: PhaseRun) -> JournalLine:
        """Record `phase` of `card_id` in `story_id`: a `phase_upsert` event at `(story_id, card_id, phase.name)` whose
        payload is `phase` without its `attempts`, and its `phases` row. Raises as `submit` does, `LeaseLostError` once
        the bound token lost the lease."""
        payload = phase.model_dump(mode="json", exclude={"attempts"})

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event("phase_upsert", payload, story_id=story_id, card_id=card_id, phase=phase.name)
            self._rows.write_phase(
                project_id=self._project_id, run_id=self._run_id, story_id=story_id, card_id=card_id, phase=phase
            )
            return event.journal_line()

        return self.submit(job, operation="record_phase", fenced=True)

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: Attempt) -> JournalLine:
        """Record `attempt` of phase `phase_name` of `card_id` in `story_id`: an `attempt_upsert` event at
        `(story_id, card_id, phase_name, attempt.n)` whose payload is `attempt`, and its `attempts` row. Raises as
        `submit` does, `LeaseLostError` once the bound token lost the lease."""
        payload = attempt.model_dump(mode="json")

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event(
                "attempt_upsert", payload, story_id=story_id, card_id=card_id, phase=phase_name, attempt=attempt.n
            )
            self._rows.write_attempt(
                project_id=self._project_id,
                run_id=self._run_id,
                story_id=story_id,
                card_id=card_id,
                phase_name=phase_name,
                attempt=attempt,
            )
            return event.journal_line()

        return self.submit(job, operation="record_attempt", fenced=True)

    def record_notice(
        self,
        kind: str,
        payload: Mapping[str, Any],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> None:
        """Record a notice: one live event of `kind` with `payload` as a plain dict at the given coordinates, and
        nothing else, no row of the run's tree. The coordinates need not name a recorded node.

        `kind` must be in `NOTICE_KINDS`: any other raises `ValueError` naming it before any job is submitted, so
        nothing is written and no `run_seq` is spent. Otherwise raises as `submit` does, `LeaseLostError` once the
        bound token lost the lease, with nothing committed.
        """
        if kind not in NOTICE_KINDS:
            raise ValueError(f"{kind!r} is not a notice kind: record_notice records one of {sorted(NOTICE_KINDS)}")
        notice = cast(EventKind, kind)
        body = dict(payload)

        def job(connection: sqlite3.Connection) -> None:
            self._insert_event(notice, body, story_id=story_id, card_id=card_id, phase=phase, attempt=attempt)

        self.submit(job, operation="record_notice", fenced=True)

    def save_checkpoint(
        self,
        card_id: str,
        *,
        workflow: str,
        digest: str,
        reason: str,
        agent: dict,
        saved_at: datetime,
        floor: TurnFloor | None = None,
    ) -> Checkpoint:
        """Save the next checkpoint of `card_id` in this store's run, and its floor if given, and return it.

        `seq` is 0 for the card's first row in the run and one past the highest after that, read and written in the
        job's one transaction, so concurrent saves of one card get distinct, gapless seqs, and a busy re-run leaves only
        the committed attempt's rows. `agent` is encoded first: a value JSON cannot encode raises `TypeError`; an unknown
        `reason` or a negative floor raises `sqlite3.IntegrityError`; either way nothing is written and no seq is spent.
        The returned `agent` is the decoded stored text. Raises as `submit` does, `LeaseLostError` once the bound token
        lost the lease.
        """

        def job(connection: sqlite3.Connection) -> Checkpoint:
            return self._checkpoints.insert_checkpoint(
                self._run_id,
                card_id,
                project_id=self._project_id,
                workflow=workflow,
                digest=digest,
                reason=reason,
                agent=agent,
                saved_at=saved_at,
                floor=floor,
            )

        return self.submit(job, operation="save_checkpoint", fenced=True)

    def latest_checkpoint(self, card_id: str) -> Checkpoint | None:
        """The highest-`seq` checkpoint of `card_id` in this store's run, any reason, with its floor, or `None`. Read on
        the read connection."""
        return self.read(lambda connection: self._checkpoints.latest_checkpoint(self._run_id, card_id, connection=connection))

    def latest_turn_checkpoint(self, card_id: str) -> Checkpoint | None:
        """The highest-`seq` `turn` checkpoint of `card_id` in this store's run, or `None`. Read on the read connection."""
        return self.read(
            lambda connection: self._checkpoints.latest_turn_checkpoint(self._run_id, card_id, connection=connection)
        )

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> Checkpoint | None:
        """The newest open checkpoint of `card_id` for `workflow`, across every run, or `None`. Read on the read
        connection.

        `None` when the card's newest row (any run, any workflow; latest `saved_at`, then highest `seq`) is `done` or
        belongs to a run whose status is exactly `canceled` or `cancelled`; else the newest `turn`/`parked`/`escalated`
        row of `workflow` outside such a run. A run with no `runs` row is not canceled.
        """
        return self.read(
            lambda connection: self._checkpoints.latest_open_checkpoint(card_id, workflow, connection=connection)
        )

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        """Every distinct `(card_id, workflow)` with a checkpoint under `run_id` (the argument, not this store's run), any
        reason, ordered by `card_id`, then `workflow`. Read on the read connection."""
        return self.read(lambda connection: self._checkpoints.checkpoint_cards(run_id, connection=connection))

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> bool:
        """Queue `body` for `card_id` of `run_id` under this store's project and `key`, once, as a `pending` row.

        `run_id` is the argument, not this store's run. `True` when the row was inserted; `False` when this project
        already had a row of `key`, in whatever state, which is left exactly as it was. Only the key collision is
        ignored: a `None` body or any other refused value raises `sqlite3.IntegrityError` with nothing written. Raises as
        `submit` does, `LeaseLostError` once the bound token lost the lease.
        """

        def job(connection: sqlite3.Connection) -> bool:
            return self._outbox.enqueue_comment(
                project_id=self._project_id, run_id=run_id, card_id=card_id, key=key, body=body, now=now
            )

        return self.submit(job, operation="enqueue_comment", fenced=True)

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        """Record that this project's comment `key` is on the board as `comment_id`, posted at `now`; it leaves
        `pending_comments`. An unknown key changes nothing. Raises as `submit` does, `LeaseLostError` once the bound
        token lost the lease."""

        def job(connection: sqlite3.Connection) -> None:
            self._outbox.mark_comment_posted(key, comment_id, now, project_id=self._project_id)

        self.submit(job, operation="mark_comment_posted", fenced=True)

    def record_comment_failure(self, key: str) -> int:
        """Count one failed post of this project's comment `key` and return the new `failed_attempts`, 0 for an unknown
        key. A `pending` row reaching `COMMENT_ATTEMPTS` becomes `abandoned`; a `posted` row stays `posted`. Raises as
        `submit` does, `LeaseLostError` once the bound token lost the lease."""

        def job(connection: sqlite3.Connection) -> int:
            return self._outbox.record_comment_failure(key, project_id=self._project_id)

        return self.submit(job, operation="record_comment_failure", fenced=True)

    def pending_comments(self, run_id: str | None = None, card_ids: Iterable[str] | None = None) -> list[CommentRow]:
        """Every `pending` comment of every project, oldest `created_at` first, then insertion order. Read on the read
        connection.

        Each given filter narrows and they are ANDed; `card_ids` matches across runs, is read once, and an empty one
        matches nothing.
        """
        return self.read(lambda connection: self._outbox.pending_comments(run_id, card_ids, connection=connection))

    def load_run(self, run_id: str) -> Run | None:
        """`run_id`'s tree as the projection holds it, as `RunQueries.load_run` assembles it, or `None` when the run has
        no `runs` row. Any run, this store's or another's. Read on the read connection."""
        return self.read(lambda connection: self._queries.load_run(run_id, connection=connection))

    def replay_events(self, run_id: str) -> Run:
        """The tree `run_id`'s node events replay to, writing nothing. Any run, this store's or another's.

        Read on the read connection: only committed events are seen, and events of any other kind are skipped. A run
        with no node event raises `JournalError` naming it; `DbEvents.run_lines`' and `RunReplay.replay`'s own errors
        propagate unchanged. Raises as `read` does.
        """
        return self._replay.replay(self.read(lambda connection: self._node_lines(run_id, connection)))

    def rebuild_from_events(self, run_id: str, *, force: bool = False) -> Run:
        """Replace `run_id`'s `runs`, `stories`, `subtasks`, `phases` and `attempts` rows with the tree its node events
        replay to, and return that tree.

        Any run, this store's or another's; every row written carries this store's `project_id`. One fenced job that
        never batches: the events are read, replayed and checked and the rows deleted and rewritten in its one
        transaction, so a raise anywhere leaves every row as it was. A run with no node event raises `JournalError`
        naming it; a `run_upsert` naming another run raises `JournalError` naming both. Unless `force`, a projection
        holding a value no event recorded for that node (a `foreign` mismatch of `RunReplay.diverging`) raises
        `ProjectionDivergedError` with those mismatches, in tree-walk order, before any row changes; `stale` mismatches
        never refuse, and a run with no `runs` row has none. `DbEvents.run_lines`', `RunReplay.replay`'s and
        `RunQueries.load_run`'s errors propagate unchanged; `force` skips the projection read, so it also repairs a
        projection the records refuse. The row-only tables and `events` are never touched, no `run_seq` is spent and no
        file is read. Raises as `submit` does, `LeaseLostError` once the bound token lost the lease.
        """

        def job(connection: sqlite3.Connection) -> Run:
            lines = self._node_lines(run_id, connection)
            run = self._replay.replay(lines)
            if run.id != run_id:
                raise JournalError(
                    f"journal of run {run_id!r} has a run_upsert naming run {run.id!r}: refusing to key its projection"
                    " under two ids"
                )
            if not force:
                projection = self._queries.load_run(run_id, connection=connection)
                if projection is not None:
                    foreign = [mismatch for mismatch in self._replay.diverging(lines, projection) if mismatch.kind == "foreign"]
                    if foreign:
                        raise ProjectionDivergedError(run_id, foreign)
            self._rows.delete_run(run_id)
            self._rows.write_run(project_id=self._project_id, run_id=run_id, run=run)
            for story in run.stories:
                self._rows.write_story(project_id=self._project_id, run_id=run_id, story=story)
                for subtask in story.subtasks:
                    self._rows.write_subtask(
                        project_id=self._project_id, run_id=run_id, story_id=story.card_id, subtask=subtask
                    )
                    for phase in subtask.phases:
                        self._rows.write_phase(
                            project_id=self._project_id,
                            run_id=run_id,
                            story_id=story.card_id,
                            card_id=subtask.card_id,
                            phase=phase,
                        )
                        for attempt in phase.attempts:
                            self._rows.write_attempt(
                                project_id=self._project_id,
                                run_id=run_id,
                                story_id=story.card_id,
                                card_id=subtask.card_id,
                                phase_name=phase.name,
                                attempt=attempt,
                            )
            return run

        return self.submit(job, operation="rebuild_from_events", fenced=True)

    def take_lease(
        self,
        *,
        token: str,
        pid: int,
        host: str,
        now: datetime,
        is_live: Callable[[LeaseRow], bool],
        claims: Iterable[str] = (),
    ) -> LeaseTake:
        """Take this run's lease under `token`, with every key of `claims`, in one transaction, and bind the store to it.

        `claims` is read once, before the job, so a busy re-run claims every key. A live lease of this run under another
        token (by `is_live`) raises `LeaseHeldError`; then the first key, in the order given, that another run of this
        project holds under a live lease raises `ClaimHeldError`; only then are the lease (window open, acquired and
        beating at `now`) and every claim upserted and one live event inserted: `lease_acquired`, with the claim keys in
        the order given, when nothing was displaced; `lease_taken_over`, naming the displaced row's pid, host and
        heartbeat, otherwise, even under the same token. The event spends a `run_seq` and is no node line. Any raise
        rolls all of it back, spends no `run_seq` and leaves the bound token as it was; on success the store is bound to
        `token` after the commit and before any other job runs. Unfenced. A refusal is then recorded as one
        `claim_conflict` event by a job of its own, and the same exception object is raised; an `Exception` from that
        job is logged as a warning naming the run and the failure, and the refusal is still raised. Raises as `submit`
        does.
        """
        keys = tuple(claims)

        def job(connection: sqlite3.Connection) -> LeaseTake:
            taken = self._leases.take_lease(
                self._run_id,
                project_id=self._project_id,
                token=token,
                pid=pid,
                host=host,
                now=now,
                is_live=is_live,
                claims=keys,
            )
            displaced = taken.displaced
            if displaced is None:
                self._insert_event("lease_acquired", {"token": token, "pid": pid, "host": host, "claims": list(keys)})
            else:
                self._insert_event(
                    "lease_taken_over",
                    {
                        "token": token,
                        "pid": pid,
                        "host": host,
                        "displaced": {
                            "pid": displaced.pid,
                            "host": displaced.host,
                            "heartbeat_at": iso(displaced.heartbeat_at),
                        },
                    },
                )
            return taken

        try:
            return self.submit(job, operation="take_lease", after_commit=lambda: self.bind_lease(token))
        except (LeaseHeldError, ClaimHeldError) as refusal:
            self._record_claim_conflict(refusal)
            raise

    def _record_claim_conflict(self, refusal: LeaseHeldError | ClaimHeldError) -> None:
        key = refusal.key if isinstance(refusal, ClaimHeldError) else None
        holder = refusal.holder
        payload = {"key": key, "holder_run": holder.run_id, "holder_pid": holder.pid, "holder_host": holder.host}
        try:
            self.submit(lambda connection: self._insert_event("claim_conflict", payload), operation="claim_conflict")
        except Exception as failure:
            _log.warning(
                "run %s: take_lease was refused but its claim_conflict event was not recorded: %s",
                self._run_id,
                failure,
                exc_info=True,
            )

    def release_claims(self, token: str) -> None:
        """Delete this run's claims held under `token`; any other row is untouched. Unfenced. Raises as `submit` does."""
        self.submit(lambda connection: self._leases.release_claims(self._run_id, token), operation="release_claims")

    def replace_claims(
        self, token: str, *, now: datetime, is_live: Callable[[LeaseRow], bool], claims: Iterable[str]
    ) -> None:
        """Make this run's claims under `token` in this project exactly the keys of `claims`, in one transaction, or
        change nothing.

        `claims` is read once, before the job, so a busy re-run writes the same keys. Fenced: once the store is bound,
        a bound token that no longer holds the run's lease raises `LeaseLostError`. Then the first key, in the order
        given, that another run of this project holds under a live lease (by `is_live`) raises `ClaimHeldError`, the
        same object `DbLeases.replace_claims` raised. Either refusal writes nothing. Otherwise the rows become what
        `DbLeases.replace_claims` makes them, a kept key keeping its `claimed_at` and a new one claimed at `now`. No
        event is written and no `run_seq` is spent, on success or on a refusal. Raises as `submit` does.
        """
        keys = tuple(claims)
        self.submit(
            lambda connection: self._leases.replace_claims(
                self._run_id, project_id=self._project_id, token=token, now=now, is_live=is_live, claims=keys
            ),
            operation="replace_claims",
            fenced=True,
        )

    def beat(self, token: str, now: datetime) -> None:
        """Move this run's lease heartbeat to `now`, if `token` still holds it; otherwise nothing changes.

        Unfenced. May share one transaction, in a savepoint of its own, with the `beat`, `close_window` and
        `set_lease_holder` calls waiting directly behind it, in queue order. Raises as `submit` does.
        """
        self.submit(lambda connection: self._leases.beat(self._run_id, token, now), operation="beat", coalesce=True)

    def close_window(self, token: str) -> None:
        """Stop this run's lease under `token` accepting control requests; otherwise nothing changes.

        Unfenced. May share one transaction, in a savepoint of its own, with the `beat`, `close_window` and
        `set_lease_holder` calls waiting directly behind it, in queue order. Raises as `submit` does.
        """
        self.submit(lambda connection: self._leases.close_window(self._run_id, token), operation="close_window", coalesce=True)

    def release_lease(self, token: str) -> None:
        """Delete this run's lease, if `token` still holds it; otherwise nothing changes. Unfenced. Raises as `submit`
        does."""
        self.submit(lambda connection: self._leases.release_lease(self._run_id, token), operation="release_lease")

    def adopt_lease(self, token: str) -> LeaseRow:
        """Bind this store to `token`, which already holds this run's lease, and return that row; nothing is taken.

        For the detached child of `unlit run --detach`, whose parent took the lease and handed it off. If the row is
        gone or carries another token, `LeaseLostError` names the row in place, or `None`, and the store stays as bound
        as it was. Otherwise the store is bound to `token` after the job and before any other job runs. Unfenced.
        Raises as `submit` does.
        """

        def job(connection: sqlite3.Connection) -> LeaseRow:
            current = self._leases.read_lease(self._run_id)
            if current is None or current.token != token:
                raise LeaseLostError(self._run_id, current)
            return current

        return self.submit(job, operation="adopt_lease", after_commit=lambda: self.bind_lease(token))

    def set_lease_holder(self, token: str, *, pid: int, host: str) -> None:
        """Name `pid` on `host` as this run's lease holder, if `token` still holds it; otherwise nothing changes.

        Unfenced. May share one transaction, in a savepoint of its own, with the `beat`, `close_window` and
        `set_lease_holder` calls waiting directly behind it, in queue order. Raises as `submit` does.
        """
        self.submit(
            lambda connection: self._leases.set_lease_holder(self._run_id, token, pid=pid, host=host),
            operation="set_lease_holder",
            coalesce=True,
        )

    def pending_controls(self, token: str) -> list[ControlRow]:
        """This run's unhandled requests addressed to `token`, in `seq` order. Read on the read connection: it never
        waits for a job and from inside one sees only committed rows."""
        return self.read(lambda connection: self._leases.pending_controls(self._run_id, token, connection=connection))

    def mark_control_handled(self, seq: int, now: datetime) -> None:
        """Record that this run's pending request `seq` was applied at `now`, and its `control_handled` event, in one
        transaction.

        Only a pending request is marked: an unknown `seq`, or one already handled, changes nothing and writes no event,
        so the first `handled_at` stands. The payload is the command, `control_seq` and `handled_at`; the event's `ts`
        is the clock read inside the job. If the event insert raises, the mark is rolled back with it. Unfenced. Raises
        as `submit` does.
        """

        def job(connection: sqlite3.Connection) -> None:
            handled = self._leases.mark_control_handled(self._run_id, seq, now)
            if handled is not None:
                self._insert_event(
                    "control_handled", {"command": handled.command, "control_seq": handled.seq, "handled_at": iso(now)}
                )

        self.submit(job, operation="mark_control_handled")

    def _drain(self) -> None:
        try:
            held: list[_Job | None] = []
            while (job := held.pop() if held else self._jobs.get()) is not None:
                if not job.batches:
                    self._run_alone(job)
                    continue
                batch = [job]
                while not held:
                    try:
                        waiting = self._jobs.get_nowait()
                    except queue.Empty:
                        break
                    if waiting is not None and waiting.batches:
                        batch.append(waiting)
                    else:
                        held.append(waiting)
                if len(batch) == 1:
                    self._run_alone(job)
                else:
                    self._run_batch(batch)
        finally:
            self._client.close()

    def _run_alone(self, job: _Job) -> None:
        try:
            result = self._retry.run(lambda: self._transact(job), operation=job.operation)
            if job.after_commit is not None:
                job.after_commit()
        except BaseException as error:
            job.future.set_exception(error)
        else:
            job.future.set_result(result)

    def _run_batch(self, batch: list[_Job]) -> None:
        operation = "+".join(dict.fromkeys(job.operation for job in batch))
        try:
            outcomes = self._retry.run(lambda: self._transact_batch(batch), operation=operation)
        except BaseException as error:
            for job in batch:
                job.future.set_exception(error)
            return
        for job, (value, error) in zip(batch, outcomes, strict=True):
            if error is None:
                job.future.set_result(value)
            else:
                job.future.set_exception(error)

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        with self._client.connect() as connection:
            if not self._busy_timeout_set:
                connection.execute(f"PRAGMA busy_timeout = {round(WRITER_BUSY_TIMEOUT_SECONDS * 1000)}")
                self._busy_timeout_set = True
            with immediate(connection):
                yield connection

    def _transact(self, job: _Job) -> Any:
        with self._transaction() as connection:
            self._check_fence(job)
            return job.body(connection)

    def _transact_batch(self, batch: list[_Job]) -> list[tuple[Any, BaseException | None]]:
        outcomes: list[tuple[Any, BaseException | None]] = []
        with self._transaction() as connection:
            for n, job in enumerate(batch):
                savepoint = f"job_{n}"
                connection.execute(f"SAVEPOINT {savepoint}")
                try:
                    self._check_fence(job)
                    value = job.body(connection)
                except BaseException as error:
                    if isinstance(error, sqlite3.OperationalError) and is_busy(error):
                        raise
                    connection.execute(f"ROLLBACK TO {savepoint}")
                    connection.execute(f"RELEASE {savepoint}")
                    outcomes.append((None, error))
                else:
                    outcomes.append((value, None))
                    connection.execute(f"RELEASE {savepoint}")
        return outcomes

    def _check_fence(self, job: _Job) -> None:
        token = self._token
        if job.fenced and token is not None:
            current = self._leases.read_lease(self._run_id)
            if current is None or current.token != token:
                raise LeaseLostError(self._run_id, current)

    def _insert_event(
        self,
        kind: EventKind,
        payload: dict[str, Any],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> EventRow:
        return self._events.insert(
            project_id=self._project_id,
            run_id=self._run_id,
            ts=JournalLine.ts_text(self._clock.now()),
            kind=kind,
            payload=payload,
            source="live",
            story_id=story_id,
            card_id=card_id,
            phase=phase,
            attempt=attempt,
        )

    def _node_lines(self, run_id: str, connection: sqlite3.Connection) -> list[JournalLine]:
        lines = self._events.run_lines(run_id, connection=connection)
        if not lines:
            raise JournalError(f"run {run_id!r} has no events to replay")
        return lines

    def _open_reader(self) -> sqlite3.Connection:
        if self._closed:
            raise sqlite3.ProgrammingError(_FORKED if self._forked else _CLOSED)
        if self._reader is None:
            self._reader = self._database.open_reader()
        return self._reader


_STORES: "weakref.WeakSet[DbRunStore]" = weakref.WeakSet()
"""Every `DbRunStore` constructed in this process, held weakly for the at-fork hook."""


def _after_fork_in_child() -> None:
    for store in list(_STORES):
        store.inherit_across_fork()


os.register_at_fork(after_in_child=_after_fork_in_child)
