import asyncio
import logging
import threading
from collections.abc import Awaitable, Callable, Sequence
from datetime import datetime
from types import TracebackType
from typing import NoReturn, Protocol, cast

from unlit.kernel.identifiers import IdSource
from unlit.kernel.stop import Command, StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.domain.errors import StoreBusyError
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow

CONTROL_POLL_SECONDS = 1.0
"""How often, in seconds, a watcher looks for new control requests."""

HEARTBEAT_SECONDS = 5.0
"""How often, in seconds, a held `Lease` moves its `heartbeat_at`."""

_HEARTBEAT_THREAD = "unlit-lease-heartbeat"
"""The name of every `Lease`'s heartbeat thread."""

_log = logging.getLogger(__name__)


class _Processes(Protocol):
    """What a `Lease` asks of this machine: its host name, this process's pid, and whether a pid is alive here."""

    def host(self) -> str: ...

    def pid(self) -> int: ...

    def alive(self, pid: int) -> bool: ...


class Lease:
    """This process's claim on a run and its keys, held for a `with` block.

    Entering takes a fresh token (`ids.new().hex`) and calls `DbRunStore.take_lease` with `claims`, `now` read once from
    `clock`, and a liveness judged at that `now` against this machine's host name (`processes.host()`), asking
    `processes.alive` about each row's pid; `pid` and `host`, when given, are what the row records instead of this
    process's. A live holder of the run or of any key refuses the lease (`LeaseHeldError`, `ClaimHeldError`) before any
    thread starts; a dead one is taken over and kept in `displaced`. With `adopt=token` nothing is taken:
    `DbRunStore.adopt_lease` binds the store to that token (refusing one that no longer holds the run, with
    `LeaseLostError`), `displaced` is `None`, and one beat runs at once. Either way one daemon thread named
    `unlit-lease-heartbeat` then beats every `heartbeat` seconds, waiting on a `threading.Event`, never `time.sleep`; a
    beat that raises `StoreBusyError` is logged as a warning naming the token, and the next beat tries again; any other
    `Exception` is logged as an error naming the token, and the next beat tries again; a `LeaseLostError`, being a
    `BaseException`, ends the thread. Exiting stops and joins the thread, releases this token's claims, then this token's lease,
    and unbinds the store whatever happens. On a clean exit a release error propagates, the lease release still
    attempted after a failed claims release. When the block raised, a `StoreBusyError` from either release is logged
    as a warning and not raised, so the block's exception propagates and the unreleased row goes stale; any other
    release error propagates. A lease taken over by another process releases nothing of the new holder's.
    `reclaim(claims)` makes the lease's claims exactly `claims` under the same token, fenced, while the heartbeat goes
    on; the exit then releases the claims held at that moment. `hand_off()` stops the heartbeat and unbinds the store
    but releases nothing, for `unlit run --detach`'s child to adopt; the exit then does nothing. An entry that fails
    after the store is bound (the adopting beat, the thread start) stops the heartbeat and unbinds the store; a taken
    lease also releases its claims and lease (a busy release is logged), an adopted one releases nothing, for its parent
    handed them off.
    """

    def __init__(
        self,
        store: DbRunStore,
        *,
        clock: Clock,
        ids: IdSource,
        processes: _Processes,
        claims: Sequence[str] = (),
        heartbeat: float = HEARTBEAT_SECONDS,
        pid: int | None = None,
        host: str | None = None,
        adopt: str | None = None,
    ) -> None:
        self._store = store
        self._clock = clock
        self._ids = ids
        self._processes = processes
        self._claims = tuple(claims)
        self._heartbeat = heartbeat
        self._pid = pid
        self._host = host
        self._adopt = adopt
        self._handed_off = False
        self._stopped = threading.Event()
        self._thread: threading.Thread | None = None
        self.token = ""
        self.displaced: LeaseRow | None = None

    def __enter__(self) -> "Lease":
        if self._adopt is None:
            self.token = self._ids.new().hex
            now, is_live = self._liveness()
            taken = self._store.take_lease(
                token=self.token,
                pid=self._processes.pid() if self._pid is None else self._pid,
                host=self._processes.host() if self._host is None else self._host,
                now=now,
                is_live=is_live,
                claims=self._claims,
            )
            self.displaced = taken.displaced
            self._start_heartbeat(release=True)
        else:
            self.token = self._adopt
            self._store.adopt_lease(self.token)
            self.displaced = None
            self._start_heartbeat(release=False, first_beat=True)
        return self

    def _start_heartbeat(self, *, release: bool, first_beat: bool = False) -> None:
        try:
            if first_beat:
                self.beat()
            self._handed_off = False
            self._stopped.clear()
            thread = threading.Thread(target=self._keep_beating, name=_HEARTBEAT_THREAD, daemon=True)
            thread.start()
            self._thread = thread
        except BaseException:
            self._stop_heartbeat()
            try:
                if release:
                    try:
                        _logged_if_busy(lambda: self._store.release_claims(self.token), self.token)
                    finally:
                        _logged_if_busy(lambda: self._store.release_lease(self.token), self.token)
            finally:
                self._store.bind_lease(None)
            raise

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        if self._handed_off:
            return
        self._stop_heartbeat()
        try:
            if exc_type is None:
                try:
                    self._store.release_claims(self.token)
                finally:
                    self._store.release_lease(self.token)
            else:
                try:
                    _logged_if_busy(lambda: self._store.release_claims(self.token), self.token)
                finally:
                    _logged_if_busy(lambda: self._store.release_lease(self.token), self.token)
        finally:
            self._store.bind_lease(None)

    def hand_off(self) -> str:
        """Stop the heartbeat and unbind the store, releasing nothing; return the token, which the lease row and its
        claims keep for a child to adopt. The exit of the `with` block then does nothing."""
        self._stop_heartbeat()
        self._store.bind_lease(None)
        self._handed_off = True
        return self.token

    def beat(self) -> None:
        """Move this lease's heartbeat to the clock's reading now."""
        self._store.beat(self.token, self._clock.now())

    def reclaim(self, claims: Sequence[str]) -> None:
        """Make this lease's claims exactly the keys of `claims`, in one transaction fenced by this lease, with `now`
        read once from the clock and liveness judged as on entry.

        A kept key keeps its `claimed_at`, a new key is claimed at `now`, a key that left is released. The token, the
        lease row, `displaced`, the heartbeat thread and the store's binding do not change. `ClaimHeldError` (another
        run's live lease holds a key), `LeaseLostError` (the bound token no longer holds the run) and `StoreBusyError`
        propagate with nothing changed, and the lease is still held: its exit releases as before.
        """
        now, is_live = self._liveness()
        self._store.replace_claims(self.token, now=now, is_live=is_live, claims=claims)

    def _liveness(self) -> tuple[datetime, Callable[[LeaseRow], bool]]:
        now = self._clock.now()
        here = self._processes.host()
        return now, lambda row: row.is_live(now=now, here=here, pid_alive=self._processes.alive(row.pid))

    def close_window(self) -> None:
        """Stop this lease accepting control requests."""
        self._store.close_window(self.token)

    def _stop_heartbeat(self) -> None:
        self._stopped.set()
        if self._thread is not None:
            self._thread.join()
            self._thread = None

    def _keep_beating(self) -> None:
        while not self._stopped.wait(self._heartbeat):
            try:
                self.beat()
            except StoreBusyError as error:
                _log.warning("lease %s missed a heartbeat: %s", self.token, error)
            except Exception as error:
                _log.error("lease %s heartbeat failed: %r", self.token, error)


class LiveControl:
    """Turns a held lease's control requests into `StopSignal.request` calls, on the run's event loop.

    `store` reads the requests and marks them handled, `stop` is the run's signal, `clock` stamps each `handled_at`, and
    `watch` polls every `interval` seconds. Only requests addressed to the given token are read, so one sent to an
    earlier life of the run never reaches this one. A control never cancels the work it watches: it parks the run
    through `stop`. Work abandoned for any other reason has `stop` aborted first.
    """

    def __init__(self, store: DbRunStore, stop: StopSignal, *, clock: Clock, interval: float = CONTROL_POLL_SECONDS) -> None:
        self._store = store
        self._stop = stop
        self._clock = clock
        self._interval = interval

    def apply_pending(self, token: str) -> list[ControlRow]:
        """Apply the unhandled requests addressed to `token`, in `seq` order, and mark each handled; return them.

        Each row is requested of `stop` first, then marked handled at the clock's reading.
        """
        applied: list[ControlRow] = []
        for row in self._store.pending_controls(token):
            self._stop.request(cast(Command, row.command))
            self._store.mark_control_handled(row.seq, self._clock.now())
            applied.append(row)
        return applied

    async def apply_pending_off_loop(self, token: str) -> list[ControlRow]:
        """`apply_pending(token)` with every database call run in a worker thread, so a busy database never stalls the
        event loop.

        The order is the same: each row is requested of `stop` first, on the event loop, then marked handled. Returns
        the rows applied.
        """
        applied: list[ControlRow] = []
        for row in await asyncio.to_thread(self._store.pending_controls, token):
            self._stop.request(cast(Command, row.command))
            await asyncio.to_thread(self._store.mark_control_handled, row.seq, self._clock.now())
            applied.append(row)
        return applied

    async def watch(self, token: str) -> NoReturn:
        """Apply the requests addressed to `token` through `apply_pending_off_loop`, then sleep `interval` seconds,
        forever.

        A `StoreBusyError` is swallowed and the next tick tries again; any other error ends the watcher.
        """
        while True:
            try:
                await self.apply_pending_off_loop(token)
            except StoreBusyError:
                pass
            await asyncio.sleep(self._interval)

    async def controlled[T](self, work: Awaitable[T], *, lease: Lease) -> T:
        """Run `work` with `watch(lease.token)` beside it and return `work`'s result.

        `work` is cancelled only when the watcher crashes (its error re-raised) or on any other exception, this task's
        cancellation included; when it has not ended by then, `stop.abort()` is called first, and `work` is awaited
        through its cancellation. On every exit the watcher is cancelled and awaited, then `lease.close_window()`, then
        one final `apply_pending_off_loop` sweep, in that order, the close and the sweep in worker threads, so no
        request is accepted after the sweep. When `work` returned, an error of the close or the sweep propagates.
        Otherwise a `StoreBusyError` of either is logged as a warning naming the token and not raised, the sweep still
        attempted after a busy close, and the original error or the cancellation propagates. No task is left behind.
        """
        work_task = asyncio.ensure_future(work)
        watcher = asyncio.create_task(self.watch(lease.token))
        returned = False
        try:
            done, _ = await asyncio.wait({work_task, watcher}, return_when=asyncio.FIRST_COMPLETED)
            if work_task in done:
                result = work_task.result()
                returned = True
                return result
            watcher.result()
            raise RuntimeError("the control watcher stopped without an error")
        except BaseException:
            if not work_task.done():
                self._stop.abort()
            work_task.cancel()
            await asyncio.gather(work_task, return_exceptions=True)
            raise
        finally:
            watcher.cancel()
            await asyncio.gather(watcher, return_exceptions=True)
            if returned:
                await asyncio.to_thread(lease.close_window)
                await self.apply_pending_off_loop(lease.token)
            else:
                await _logged_if_busy_async(asyncio.to_thread(lease.close_window), lease.token)
                await _logged_if_busy_async(self.apply_pending_off_loop(lease.token), lease.token)


def _logged_if_busy(write: Callable[[], object], token: str) -> None:
    try:
        write()
    except StoreBusyError as error:
        _log.warning("lease %s: a cleanup write after an earlier error failed: %s", token, error)


async def _logged_if_busy_async(write: Awaitable[object], token: str) -> None:
    try:
        await write
    except StoreBusyError as error:
        _log.warning("lease %s: a cleanup write after an earlier error failed: %s", token, error)
