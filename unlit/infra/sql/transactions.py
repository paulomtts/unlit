import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def immediate(connection: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """One write transaction on `connection` that holds the database write lock from `BEGIN`; yields `connection`.

    `sqlite3` in legacy transaction mode opens an implicit transaction on the first DML statement, and `BEGIN` inside
    one raises; so an open implicit transaction is committed first. The block then runs under `BEGIN IMMEDIATE`: a
    second writer's `BEGIN IMMEDIATE` is refused (`database is locked`, `SQLITE_BUSY`) until the block ends, and a
    `BEGIN IMMEDIATE` refused here raises its `sqlite3.OperationalError` before the block runs, with nothing written.
    A normal exit commits. Any exception, including one raised by the commit itself, rolls back, so no row of the block is
    left and the connection holds no open transaction, and is re-raised unchanged.
    """
    if connection.in_transaction:
        connection.commit()
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


@contextmanager
def read_snapshot(connection: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """One read transaction on `connection`: every statement in the block sees one committed database.

    `sqlite3` in legacy transaction mode opens no transaction for a `SELECT`, so on its own each statement sees what
    was committed when it began. This executes a deferred `BEGIN` and yields `connection`: the WAL snapshot is fixed
    by the first read in the block, and every later statement in the block sees that snapshot whatever other
    connections commit meanwhile; a commit made before the first read is seen. No write lock is taken.

    Every exit, normal or by an exception, ends with `rollback()`; an exception is re-raised unchanged. It never
    commits. On a connection with a transaction already open, `BEGIN` raises `sqlite3.OperationalError`, the block does
    not run, and the open transaction is left as it was. Works on every connection `RunsDatabase.open_db_for_reading`
    and `RunsDatabase.open_db` return.
    """
    connection.execute("BEGIN")
    try:
        yield connection
    finally:
        connection.rollback()


def is_busy(error: sqlite3.OperationalError) -> bool:
    """Whether `error` is SQLite reporting busy or locked, extended codes included.

    `True` exactly when `error.sqlite_errorcode` is an `int` whose primary code (`& 0xFF`) is `SQLITE_BUSY` or
    `SQLITE_LOCKED`, so `SQLITE_BUSY_SNAPSHOT`, `SQLITE_BUSY_TIMEOUT` and `SQLITE_LOCKED_SHAREDCACHE` are busy too. An
    error with no code, or a `None` code, is not busy, whatever its message: the message is never read.
    """
    code = getattr(error, "sqlite_errorcode", None)
    return isinstance(code, int) and code & 0xFF in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
