import os
import sqlite3
import tempfile
from collections.abc import Callable
from pathlib import Path

_SIDECARS = ("-wal", "-shm", "-journal")


def copy_database(open_source: Callable[[], sqlite3.Connection], target: Path) -> None:
    """Copy the database `open_source()` connects to into the new file `target`, through SQLite's online-backup API.

    The copy is built in a fresh temporary file `.<target name>.*.tmp` beside `target`, in one backup step with no page
    limit, then linked into place with `os.link`, which never overwrites: a `target` that exists by then raises
    `FileExistsError` as it is. The source connection is closed whatever happens. On every path, success or failure,
    the temporary file and its `-wal`, `-shm` and `-journal` sidecars are removed. `target` and its folder are not
    checked: the caller does that.
    """
    handle, name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    os.close(handle)
    temporary = Path(name)
    try:
        source = open_source()
        try:
            writer = sqlite3.connect(temporary)
            try:
                source.backup(writer)
            finally:
                writer.close()
        finally:
            source.close()
        os.link(temporary, target)
    finally:
        for leftover in (temporary, *(temporary.with_name(temporary.name + suffix) for suffix in _SIDECARS)):
            leftover.unlink(missing_ok=True)
