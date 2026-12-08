import os
import sqlite3
from collections.abc import Callable
from pathlib import Path

_FIRST_PAUSE = 0.05
_PAUSE_CAP = 0.5


def enable_wal(
    connection: sqlite3.Connection,
    deadline_seconds: float,
    monotonic: Callable[[], float],
    sleep: Callable[[float], None],
) -> None:
    """Switch `connection` to WAL mode, retrying while the database is locked.

    SQLite fails `PRAGMA journal_mode=WAL` at once, without its busy handler, against another connection's write lock
    on a database still in rollback-journal mode. So on `sqlite3.OperationalError` whose text contains `database is
    locked`, it pauses and tries again: the first pause is 0.05 s, each later one doubles up to 0.5 s, and each is
    clamped to the time left before `monotonic()` (read once, before the first attempt) plus `deadline_seconds`. When no
    time is left, the last error is re-raised unchanged, with no further pause. Any other error is raised on the first
    attempt, with no pause. Uncontended, the pragma runs once and `sleep` is never called.
    """
    deadline = monotonic() + deadline_seconds
    pause = _FIRST_PAUSE
    while True:
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            return
        except sqlite3.OperationalError as error:
            if "database is locked" not in str(error):
                raise
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise
            sleep(min(pause, remaining))
            pause = min(pause * 2, _PAUSE_CAP)


def open_read_only(location: Path, timeout: float) -> sqlite3.Connection:
    """A connection, usable from any thread, that reads the existing file `location` and refuses every write.

    It sees what other connections commit after the open, and when it closes no file is left beside `location` that
    was not there before, unless another connection is open. The one exception is a `location` with neither
    `<name>-wal` nor `<name>-shm` beside it, where the file or its folder cannot be written: it is read `immutable`
    (no lock, nothing created, the rows as they are at open), so reading never needs write access. `timeout` is the
    busy wait in seconds.
    """
    if any(location.with_name(location.name + suffix).exists() for suffix in ("-wal", "-shm")):
        mode = "mode=ro"
    elif os.access(location.parent, os.W_OK) and os.access(location, os.W_OK):
        mode = "mode=rw"
    else:
        mode = "immutable=1"
    connection = sqlite3.connect(
        f"{location.absolute().as_uri()}?{mode}", uri=True, timeout=timeout, check_same_thread=False
    )
    try:
        connection.execute("PRAGMA query_only=ON")
    except BaseException:
        connection.close()
        raise
    return connection


def live_reader_uri(location: Path) -> str:
    """A `mode=ro` URI on `location`, never `immutable`: each statement sees what was committed when it began."""
    return f"{location.absolute().as_uri()}?mode=ro"
