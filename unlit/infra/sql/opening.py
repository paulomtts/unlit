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


def read_only_uri(location: Path) -> str:
    """A URI that opens the existing file `location` without writing or creating anything.

    `immutable=1` (no lock, nothing created, the rows as they are at open) when neither `<name>-wal` nor `<name>-shm`
    exists beside `location`, so no connection holds the file; else `mode=ro`, which reads the rows live.
    """
    settled = not any(location.with_name(location.name + suffix).exists() for suffix in ("-wal", "-shm"))
    return f"{location.absolute().as_uri()}?{'immutable=1' if settled else 'mode=ro'}"


def live_reader_uri(location: Path) -> str:
    """A `mode=ro` URI on `location`, never `immutable`: each statement sees what was committed when it began."""
    return f"{location.absolute().as_uri()}?mode=ro"
