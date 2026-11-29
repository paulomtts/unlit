import sqlite3
from pathlib import Path

from unlit.platform.files import LocalFiles
from unlit.platform.sql.client import SqliteClient


class LocalDataFolder:
    def __init__(self, store: SqliteClient, files: LocalFiles, folder: Path) -> None:
        self._store = store
        self._files = files
        self._folder = folder

    def registered(self) -> int | None:
        try:
            with self._store.peek() as connection:
                if connection is None:
                    return None
                if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'projects'").fetchone() is None:
                    return 0
                return connection.execute("SELECT COUNT(DISTINCT root_path) FROM projects").fetchone()[0]
        except sqlite3.DatabaseError:
            return None

    def erase(self) -> None:
        self._store.close()
        self._files.delete_tree(self._folder)
