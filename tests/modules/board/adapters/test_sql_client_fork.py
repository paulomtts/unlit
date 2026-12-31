"""Unit: a process forks beside its `SqliteClient` connections only when no other live thread holds one.

Every other thread is held by an event and has ended when its test ends."""

import os
import sqlite3
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager

import pytest

from tests.modules.board.adapters.client_threads import HANG_GUARD, Worker
from unlit.infra.process_fork import fork_session
from unlit.infra.sql.client import (
    ForkWithLiveConnectionsError,
    Migration,
    SqliteClient,
    close_every_connection,
    close_for_fork,
)

MIGRATIONS = (Migration(1, ("CREATE TABLE marks (n INTEGER)",)),)


@pytest.fixture(autouse=True)
def no_connection_left_by_another_test() -> None:
    """Close what the clients of earlier tests of this process still hold, so a thread of this test whose ident an
    ended thread of theirs had is not taken for a holder."""
    close_every_connection()


def opened(client: SqliteClient) -> sqlite3.Connection:
    """The calling thread's connection of `client`, once it has answered a query."""
    with client.connect() as connection:
        connection.execute("SELECT 1").fetchone()
        return connection


def closed_again(client: SqliteClient) -> None:
    """Open the calling thread's connection of `client`, then close it."""
    opened(client)
    client.close()


@contextmanager
def alive(first: Callable[[], object], then: Callable[[], object] = lambda: None, name: str = "holder") -> Iterator[list[object]]:
    """A live thread named `name` that runs `first`, then waits until the block exits, then runs `then`.

    The list holds what `first` answered while the block runs, and also what `then` answered or raised once the
    thread has ended after the block."""
    ready, release = threading.Event(), threading.Event()
    said: list[object] = []

    def work() -> object:
        try:
            said.append(first())
        finally:
            ready.set()
        assert release.wait(HANG_GUARD)
        return then()

    worker = Worker(work, name=name)
    worker.start()
    try:
        assert ready.wait(HANG_GUARD) and said, "the thread did not start holding"
        yield said
    finally:
        release.set()
        said.append(worker.ended())


def test_closing_for_a_fork_closes_the_caller_s_connection_and_those_of_ended_threads(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    mine = opened(client)
    theirs = Worker(lambda: opened(client))
    theirs.start()
    ended = theirs.ended()

    close_for_fork()

    for old in (ended, mine):
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            old.execute("SELECT 1")
    assert opened(client) is not mine


def test_a_live_thread_that_holds_a_connection_refuses_the_fork_and_nothing_is_closed(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    mine = opened(client)

    with alive(lambda: opened(client), then=lambda: opened(client)) as holder:
        with pytest.raises(ForkWithLiveConnectionsError) as refused:
            close_for_fork()
        after = opened(client)

    assert (str(refused.value), after is mine, holder[1] is holder[0]) == (
        f"cannot fork: thread holder holds an open connection to {tmp_path / 'unlit.db'}; "
        "a child forked now could lose a committed write or hang inside SQLite",
        True,
        True,
    )


def test_a_live_thread_that_closed_its_connection_does_not_refuse(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    mine = opened(client)

    with alive(lambda: closed_again(client)):
        close_for_fork()

    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        mine.execute("SELECT 1")


def test_the_second_client_s_live_thread_refuses_before_the_first_client_is_closed(tmp_path):
    first = SqliteClient(tmp_path / "first.db", MIGRATIONS)
    second = SqliteClient(tmp_path / "second.db", MIGRATIONS)
    mine = (opened(first), opened(second))

    with alive(lambda: opened(second), then=lambda: opened(second)) as holder:
        with pytest.raises(ForkWithLiveConnectionsError) as refused:
            close_for_fork()
        after = (opened(first), opened(second))

    assert (str(refused.value), after[0] is mine[0], after[1] is mine[1], holder[1] is holder[0]) == (
        f"cannot fork: thread holder holds an open connection to {tmp_path / 'second.db'}; "
        "a child forked now could lose a committed write or hang inside SQLite",
        True,
        True,
        True,
    )


def test_fork_session_refuses_before_a_child_exists(tmp_path, monkeypatch):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    log = tmp_path / "child.log"
    log.touch()
    piped: list[bool] = []

    def recording() -> tuple[int, int]:
        piped.append(True)
        raise AssertionError("a pipe was made")

    def body() -> None:
        os.write(1, b"ran\n")

    with alive(lambda: opened(client)):
        monkeypatch.setattr(os, "pipe", recording)
        with pytest.raises(ForkWithLiveConnectionsError):
            fork_session(body, log)
        monkeypatch.undo()

    assert (piped, log.read_text()) == ([], "")


def test_a_fork_beside_threads_that_hold_no_connection_goes_on(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    opened(client)
    log = tmp_path / "child.log"
    log.touch()

    def body() -> None:
        os.write(1, b"forked\n")

    with alive(lambda: None, name="idle"):
        pid, go, _ = fork_session(body, log)
    try:
        go()
    finally:
        _, status = os.waitpid(pid, 0)

    assert (os.waitstatus_to_exitcode(status), log.read_text()) == (0, "forked\n")
