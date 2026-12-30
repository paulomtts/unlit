"""Unit: the connections a `SqliteClient` keeps for its threads, when threads end, start, close and fork at one moment.

Each race is held open at the point that matters, never repeated until it shows."""

import os
import signal
import sqlite3
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from unlit.infra.sql.client import Migration, SqliteClient

MIGRATIONS = (Migration(1, ("CREATE TABLE marks (n INTEGER)",)),)
HANG_GUARD = 20
"""Seconds after which a wait gives up, so a deadlock fails the test instead of stopping the suite."""

Close = Callable[["Watched"], None]


class Watched(sqlite3.Connection):
    """A connection that calls `Watched.closing` with itself before it closes."""

    closing: Close = staticmethod(lambda _connection: None)

    def close(self) -> None:
        Watched.closing(self)
        super().close()


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SqliteClient:
    """A client whose connections are `Watched`."""
    real = sqlite3.connect
    monkeypatch.setattr(sqlite3, "connect", lambda *args, **given: real(*args, **given, factory=Watched))
    monkeypatch.setattr(Watched, "closing", staticmethod(lambda _connection: None))
    return SqliteClient(tmp_path / "unlit.db", MIGRATIONS)


def marks(client: SqliteClient) -> int:
    with client.connect() as connection:
        return connection.execute("SELECT count(*) FROM marks").fetchone()[0]


class Worker(threading.Thread):
    """A thread that runs `work` and keeps what it answered or raised."""

    def __init__(self, work: Callable[[], object], name: str | None = None) -> None:
        super().__init__(daemon=True, name=name)
        self._work = work
        self.answer: object = None

    def run(self) -> None:
        try:
            self.answer = self._work()
        except Exception as error:
            self.answer = error

    def ended(self) -> object:
        """What the thread answered or raised, once it has ended."""
        self.join(HANG_GUARD)
        assert not self.is_alive(), "the thread hangs"
        return self.answer


def answered(work: Callable[[], object]) -> object:
    """What `work` answers or raises on a thread of its own."""
    thread = Worker(work)
    thread.start()
    return thread.ended()


def closing_all_as_it_opens(monkeypatch: pytest.MonkeyPatch) -> None:
    """Another thread closes every connection of the client right after the next one was registered, once."""
    real = SqliteClient._side_file_ids
    closed: list[bool] = []

    def closing_once(self: SqliteClient) -> tuple[tuple[int, int] | None, ...]:
        if not closed:
            closed.append(True)
            answered(self.close_all)
        return real(self)

    monkeypatch.setattr(SqliteClient, "_side_file_ids", closing_once)


def after_some_ended(client: SqliteClient) -> list[int]:
    """The idents of five threads that each opened a connection of `client` and have ended, all alive at one time.

    A thread started now takes the ident of one of them; the others stay for it to forget."""
    all_open = threading.Barrier(5, timeout=HANG_GUARD)

    def work() -> int:
        marks(client)
        all_open.wait()
        return threading.get_ident()

    threads = [Worker(work) for _ in range(5)]
    for thread in threads:
        thread.start()
    return [int(str(thread.ended())) for thread in threads]


@contextmanager
def held_at_its_first_close(client: SqliteClient, monkeypatch: pytest.MonkeyPatch) -> Iterator[Worker]:
    """A thread that opens a connection and is held as it closes the first connection of an ended thread; let go on exit."""
    reached, go = threading.Event(), threading.Event()

    def closing(_connection: Watched) -> None:
        if threading.current_thread() is first and not reached.is_set():
            reached.set()
            assert go.wait(HANG_GUARD)

    first = Worker(lambda: marks(client))
    monkeypatch.setattr(Watched, "closing", staticmethod(closing))
    first.start()
    assert reached.wait(HANG_GUARD)
    try:
        yield first
    finally:
        go.set()


def test_two_threads_that_meet_the_same_ended_threads_both_open(client: SqliteClient, monkeypatch: pytest.MonkeyPatch):
    after_some_ended(client)

    with held_at_its_first_close(client, monkeypatch) as first:
        second = Worker(lambda: marks(client))
        second.start()
        answer = second.ended()

    assert (first.ended(), answer) == (0, 0)


def test_a_new_thread_with_the_ident_of_an_ended_one_keeps_its_connection(client: SqliteClient, monkeypatch: pytest.MonkeyPatch):
    ended = after_some_ended(client)
    opened, last = threading.Event(), threading.Event()

    def work() -> tuple[bool, int]:
        marks(client)
        opened.set()
        assert last.wait(HANG_GUARD)
        return threading.get_ident() in ended, marks(client)

    with held_at_its_first_close(client, monkeypatch) as first:
        new = Worker(work)
        new.start()
        assert opened.wait(HANG_GUARD)
    answer = first.ended()
    last.set()

    assert (answer, new.ended()) == (0, (True, 0))


def test_a_thread_whose_connection_is_closed_as_it_opens_opens_a_fresh_one_next(client: SqliteClient, monkeypatch: pytest.MonkeyPatch):
    closing_all_as_it_opens(monkeypatch)

    with pytest.raises(sqlite3.ProgrammingError):
        marks(client)

    assert marks(client) == 0


def test_a_block_nested_in_one_whose_connection_was_closed_leaves_no_transaction_open(
    client: SqliteClient, monkeypatch: pytest.MonkeyPatch,
):
    closing_all_as_it_opens(monkeypatch)
    left_open: list[bool] = []

    def nested() -> None:
        with client.connect():
            with client.connect() as inner:
                inner.execute("BEGIN IMMEDIATE")
            left_open.append(inner.in_transaction)

    with pytest.raises(sqlite3.ProgrammingError):
        nested()

    assert left_open == [False]


def test_a_block_after_a_nested_one_that_lost_its_connection_ends_its_own_transaction(client: SqliteClient):
    left_open: list[bool] = []

    def interrupted() -> None:
        with client.connect():
            try:
                with client.connect():
                    answered(client.close_all)
            except sqlite3.ProgrammingError:
                pass
            with client.connect() as fresh:
                fresh.execute("BEGIN IMMEDIATE")
            left_open.append(fresh.in_transaction)

    with pytest.raises(sqlite3.ProgrammingError):
        interrupted()

    assert left_open == [False]


class Contended:
    """The lock `real`, which sets `met` when a thread that asks for it finds it held, before that thread waits."""

    def __init__(self, real: threading.Lock, met: threading.Event) -> None:
        self._real = real
        self._met = met

    def __enter__(self) -> None:
        if not self._real.acquire(blocking=False):
            self._met.set()
            self._real.acquire()

    def __exit__(self, *_: object) -> None:
        self._real.release()


def test_a_thread_that_opens_while_another_looks_for_ended_ones_keeps_its_connection(
    client: SqliteClient, monkeypatch: pytest.MonkeyPatch,
):
    real = threading.enumerate
    opened, opened_or_waiting, last = threading.Event(), threading.Event(), threading.Event()
    started: list[Worker] = []

    def work() -> int:
        marks(client)
        opened.set()
        opened_or_waiting.set()
        assert last.wait(HANG_GUARD)
        return marks(client)

    def looking() -> list[threading.Thread]:
        seen = real()
        if not started:
            started.append(Worker(work))
            started[0].start()
            assert opened_or_waiting.wait(HANG_GUARD)
        return seen

    monkeypatch.setattr(client, "_lock", Contended(client._lock, opened_or_waiting))
    monkeypatch.setattr(threading, "enumerate", looking)

    mine = marks(client)
    assert opened.wait(HANG_GUARD)
    last.set()

    assert (mine, started[0].ended()) == (0, 0)


def test_a_connection_of_an_ended_thread_that_cannot_be_closed_is_logged_and_the_new_thread_works(
    client: SqliteClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture,
):
    after_some_ended(client)

    def refusing(_connection: Watched) -> None:
        raise sqlite3.OperationalError("no close today")

    monkeypatch.setattr(Watched, "closing", staticmethod(refusing))

    assert (answered(lambda: marks(client)), "closing a connection failed" in caplog.text) == (0, True)


def test_every_connection_of_an_ended_thread_is_closed_the_one_under_the_new_threads_ident_too(
    client: SqliteClient, monkeypatch: pytest.MonkeyPatch,
):
    after_some_ended(client)
    closed: list[Watched] = []
    monkeypatch.setattr(Watched, "closing", staticmethod(closed.append))

    assert (answered(lambda: marks(client)), len(closed)) == (0, 5)


def in_a_child(work: Callable[[], bytes]) -> bytes:
    """What `work` answers in a forked child, or `b"hangs"` when it has not ended after `HANG_GUARD` seconds."""
    read, write = os.pipe()
    pid = os.fork()
    if pid == 0:
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        signal.alarm(HANG_GUARD)
        try:
            os.write(write, work())
        finally:
            os._exit(0)
    os.close(write)
    with os.fdopen(read, "rb") as answer:
        said = answer.read()
    os.waitpid(pid, 0)
    return said or b"hangs"


def test_a_child_forked_while_a_thread_registers_a_connection_opens_its_own(client: SqliteClient, monkeypatch: pytest.MonkeyPatch):
    reached, go = threading.Event(), threading.Event()
    real = threading.enumerate

    def held() -> list[threading.Thread]:
        if threading.current_thread().name == "registering":
            reached.set()
            assert go.wait(HANG_GUARD)
        return real()

    monkeypatch.setattr(threading, "enumerate", held)
    registering = Worker(lambda: marks(client), name="registering")
    registering.start()
    assert reached.wait(HANG_GUARD)

    said = in_a_child(lambda: str(marks(client)).encode())
    go.set()

    assert (said, registering.ended()) == (b"0", 0)


def test_a_forked_child_closes_no_connection_it_inherited(client: SqliteClient, monkeypatch: pytest.MonkeyPatch):
    opened, last = threading.Event(), threading.Event()

    def work() -> int:
        marks(client)
        opened.set()
        assert last.wait(HANG_GUARD)
        return marks(client)

    other = Worker(work)
    other.start()
    assert opened.wait(HANG_GUARD)
    marks(client)

    def child() -> bytes:
        closed: list[Watched] = []
        Watched.closing = staticmethod(closed.append)
        return f"{marks(client)} {len(closed)}".encode()

    said = in_a_child(child)
    last.set()

    assert (said, other.ended()) == (b"0 0", 0)
