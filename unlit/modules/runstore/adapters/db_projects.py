import sqlite3
from contextlib import AbstractContextManager, nullcontext
from datetime import datetime
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.infra.sql.client import SqliteClient


class DbProjects:
    """The `projects` rows of the run database: one per repository folder, keyed by the folder's real path.

    Both methods work on the calling thread's connection, so inside a caller's `connect()` block they share its
    transaction. Neither commits. `lookup` given `connection` runs its query on that connection instead: the client's
    connection is not opened, and the given one is neither committed, rolled back nor closed.
    """

    def __init__(self, store: SqliteClient, files: LocalFiles) -> None:
        self._store = store
        self._files = files

    def register(self, repo_dir: Path, now: datetime) -> int:
        """The id of `repo_dir`'s row, inserted with `now` when there is none.

        A row already there, from any connection, is kept with its `created_at`. Spellings of one folder share one row,
        and a folder that does not exist is stored too. Called outside a caller's block, the insert is rolled back when
        the block this call opens ends.
        """
        key = str(self._files.real_path(repo_dir))
        with self._store.connect() as connection:
            connection.execute(
                "INSERT INTO projects (repo_dir, created_at) VALUES (?, ?) ON CONFLICT(repo_dir) DO NOTHING",
                (key, now.isoformat()),
            )
            return connection.execute("SELECT id FROM projects WHERE repo_dir = ?", (key,)).fetchone()["id"]

    def lookup(self, repo_dir: Path, *, connection: sqlite3.Connection | None = None) -> int | None:
        """The id of `repo_dir`'s row, or `None`; opens no transaction and writes nothing. On `connection` when given."""
        key = str(self._files.real_path(repo_dir))
        with self._reading(connection) as reading:
            row = reading.execute("SELECT id FROM projects WHERE repo_dir = ?", (key,)).fetchone()
        return None if row is None else row["id"]

    def _reading(self, connection: sqlite3.Connection | None) -> AbstractContextManager[sqlite3.Connection]:
        return self._store.connect() if connection is None else nullcontext(connection)
