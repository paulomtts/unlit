import asyncio
import threading
from collections.abc import Awaitable, Callable, Mapping, Sequence
from contextvars import ContextVar, copy_context
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import SqliteClient
from unlit.kernel.identifiers import IdSource
from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.live_control import Lease, LiveControl
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import NoRunOpenError, RefusedValueError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Run, StoryRun, SubtaskRun


@dataclass
class _Held:
    store: DbRunStore
    lease: Lease


class DbRunHolds:
    """`RunHolds` and `RunJournal` over the run database: each hold is a store of its own run and a `Lease` on it.

    A hold belongs to the context that took or adopted it, and to every task and thread started from that context
    afterwards with the context copied. Every journal write, and `latest_checkpoint`, go into the newest open hold of
    the calling context. A calling context that took or adopted holds of which none is still open is refused with
    `NoRunOpenError`, whatever else is open. A context that never held one writes into the newest hold still open; with
    none open, `NoRunOpenError`. Safe to call from several threads."""

    def __init__(
        self,
        *,
        client: SqliteClient,
        database: RunsDatabase,
        projects: DbProjects,
        leases: DbLeases,
        events: DbEvents,
        rows: DbRunRows,
        checkpoints: DbCheckpoints,
        outbox: DbOutbox,
        queries: RunQueries,
        clock: Clock,
        ids: IdSource,
        processes: LocalProcesses,
        replay: RunReplay,
        retry: BusyRetry,
        lease: type[Lease],
        control: type[LiveControl],
        journal: type[StoreRunJournal],
    ) -> None:
        self._client = client
        self._database = database
        self._projects = projects
        self._leases = leases
        self._events = events
        self._rows = rows
        self._checkpoints = checkpoints
        self._outbox = outbox
        self._queries = queries
        self._clock = clock
        self._ids = ids
        self._processes = processes
        self._replay = replay
        self._retry = retry
        self._lease = lease
        self._control = control
        self._journal = journal
        self._open: dict[str, _Held] = {}
        self._lock = threading.Lock()
        self._mine: ContextVar[tuple[str, ...]] = ContextVar("unlit_runstore_held", default=())

    def hold(self, root: Path, run_id: str, claims: Sequence[str]) -> str:
        """Open `run_id`'s store in `root`'s project and enter a `Lease` with `claims`; answer its token. The hold
        becomes the calling context's. The lease's refusals propagate with the store closed and nothing held, and a
        `ValueError`, such as a stored row that does not read back, as `RefusedValueError`."""
        with RefusedValueError.raising():
            store = self._store(root, run_id)
            lease = self._lease(store, clock=self._clock, ids=self._ids, processes=self._processes, claims=tuple(claims))
            self._enter(store, lease)
        return lease.token

    def adopt(self, root: Path, run_id: str, token: str) -> None:
        """Open `run_id`'s store and adopt the lease `token`; the hold becomes the calling context's.
        `LeaseLostError` propagates with the store closed, and a `ValueError` as `RefusedValueError`."""
        with RefusedValueError.raising():
            store = self._store(root, run_id)
            self._enter(
                store, self._lease(store, clock=self._clock, ids=self._ids, processes=self._processes, adopt=token)
            )

    def release(self, token: str, *, failed: bool) -> None:
        """Exit the hold `token`'s lease, cleanly or as after a failure, then close its store whatever happens,
        whichever context calls it."""
        with self._lock:
            held = self._open.pop(token)
        try:
            if failed:
                held.lease.__exit__(RuntimeError, RuntimeError("the hold's block raised"), None)
            else:
                held.lease.__exit__(None, None, None)
        finally:
            held.store.close()

    def hand_off(self, token: str) -> None:
        """Hand the open hold `token`'s lease off."""
        self._held(token).lease.hand_off()

    def took_over(self, token: str) -> LeaseRow | None:
        """The lease row the open hold `token` displaced, or `None`."""
        return self._held(token).lease.displaced

    def reclaim(self, token: str, claims: Sequence[str]) -> None:
        """`Lease.reclaim(claims)` on the open hold `token`, whichever context calls; the calling context's holds play
        no part, and the other holds are untouched. `NoRunOpenError` with nothing written for a token no open hold has;
        the lease's refusals propagate unchanged."""
        with self._lock:
            held = self._open.get(token)
        if held is None:
            raise NoRunOpenError()
        held.lease.reclaim(claims)

    def set_holder(self, root: Path, run_id: str, token: str, pid: int) -> None:
        """Name `pid` on this host as the holder of `token`'s lease, over a store open for this call only."""
        store = self._store(root, run_id)
        try:
            store.set_lease_holder(token, pid=pid, host=self._processes.host())
        finally:
            store.close()

    def release_handed_off(self, root: Path, run_id: str, token: str) -> None:
        """Release `token`'s claims, then its lease even when the claims raise, over a store open for this call only."""
        store = self._store(root, run_id)
        try:
            try:
                store.release_claims(token)
            finally:
                store.release_lease(token)
        finally:
            store.close()

    def controlled[T](self, token: str, work: Callable[[], T], stop: StopSignal) -> T:
        """Run `work` on a worker thread under `LiveControl.controlled`, in an event loop of its own. It returns or
        raises only once `work`'s thread has returned: abandoned work is aborted through `stop` and waited for."""
        held = self._held(token)
        live = self._control(held.store, stop, clock=self._clock)
        return asyncio.run(live.controlled(_on_a_thread(work), lease=held.lease))

    async def controlled_async[T](self, token: str, work: Awaitable[T], stop: StopSignal) -> T:
        """Await `work` under `LiveControl.controlled` on the running loop."""
        held = self._held(token)
        return await self._control(held.store, stop, clock=self._clock).controlled(work, lease=held.lease)

    def record_run(self, run: Mapping[str, Any]) -> None:
        """Record `run` as a `Run`; its `ValidationError` propagates with nothing written."""
        self._current().record_run(Run.model_validate(run))

    def record_story(self, story: Mapping[str, Any]) -> None:
        """Record `story` as a `StoryRun`."""
        self._current().record_story(StoryRun.model_validate(story))

    def record_subtask_row(self, story_id: str, subtask: Mapping[str, Any]) -> None:
        """Record `subtask` as a `SubtaskRun` under `story_id`."""
        self._current().record_subtask(story_id, SubtaskRun.model_validate(subtask))

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: Mapping[str, Any]) -> None:
        """Record `attempt` as an `Attempt` of `phase_name`."""
        self._current().record_attempt(story_id, card_id, phase_name, Attempt.model_validate(attempt))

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
        """Record the notice through the store of the hold the calling context writes into; `NoRunOpenError` when it
        writes into none, and a kind's `ValueError` propagates unchanged."""
        self._current().record_notice(kind, payload, story_id=story_id, card_id=card_id, phase=phase, attempt=attempt)

    def latest_checkpoint(self, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        """The latest checkpoint of `card_id` in the run of the hold the calling context writes into, of reason `turn`
        only with `turn_only`."""
        store = self._current()
        return store.latest_turn_checkpoint(card_id) if turn_only else store.latest_checkpoint(card_id)

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        """Queue the comment through the store of the hold the calling context writes into, once per
        key."""
        self._current().enqueue_comment(run_id=run_id, card_id=card_id, key=key, body=body, now=now)

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        """Mark `key` posted through the store of the hold the calling context writes into."""
        self._current().mark_comment_posted(key, comment_id, now)

    def record_comment_failure(self, key: str) -> int:
        """Count one failed post of `key` through the store of the hold the calling context writes
        into."""
        return self._current().record_comment_failure(key)

    def record_phase(self, story_id: str, card_id: str, phase: PhaseEntry) -> None:
        """`RunJournal.record_phase` into the hold the calling context writes into."""
        self._journal(self._current()).record_phase(story_id, card_id, phase)

    def record_subtask(self, story_id: str, subtask: SubtaskEntry) -> None:
        """`RunJournal.record_subtask` into the hold the calling context writes into."""
        self._journal(self._current()).record_subtask(story_id, subtask)

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointEntry) -> None:
        """`RunJournal.save_checkpoint` into the hold the calling context writes into."""
        self._journal(self._current()).save_checkpoint(card_id, checkpoint)

    def _store(self, root: Path, run_id: str) -> DbRunStore:
        return DbRunStore.open(
            self._client, self._database, self._projects, self._leases, self._events, self._rows, self._checkpoints,
            self._outbox, self._queries, self._replay, self._clock, self._retry, root, run_id, self._clock.now(),
        )

    def _enter(self, store: DbRunStore, lease: Lease) -> None:
        try:
            lease.__enter__()
        except BaseException:
            store.close()
            raise
        with self._lock:
            self._open[lease.token] = _Held(store, lease)
        self._mine.set((*self._mine.get(), lease.token))

    def _held(self, token: str) -> _Held:
        with self._lock:
            return self._open[token]

    def _current(self) -> DbRunStore:
        mine = self._mine.get()
        with self._lock:
            for token in reversed(mine):
                held = self._open.get(token)
                if held is not None:
                    return held.store
            if mine or not self._open:
                raise NoRunOpenError()
            return next(reversed(self._open.values())).store


async def _on_a_thread[T](work: Callable[[], T]) -> T:
    thread = asyncio.get_running_loop().run_in_executor(None, copy_context().run, work)
    try:
        return await asyncio.shield(thread)
    except asyncio.CancelledError:
        while not thread.done():
            try:
                await asyncio.wait({thread})
            except asyncio.CancelledError:
                continue
        if not thread.cancelled():
            thread.exception()
        raise
