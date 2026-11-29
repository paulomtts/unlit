import sqlite3
from pathlib import Path

from unlit.modules.projects.adapters.local_data_folder import LocalDataFolder
from unlit.platform.files import LocalFiles
from unlit.platform.sql.client import Migration, SqliteClient
from unlit.platform.sql.tables.projects import PROJECTS


def _folder(folder: Path) -> LocalDataFolder:
    return LocalDataFolder(SqliteClient(folder / "unlit.db", (Migration(1, PROJECTS),)), LocalFiles(), folder)


def _write(path: Path, *statements: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        for statement in statements:
            connection.execute(statement)
        connection.commit()
    finally:
        connection.close()


def _plain(path: Path, sql: str) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def _project(id: str, root: str) -> str:
    return f"INSERT INTO projects (id, name, root_path, created_at) VALUES ('{id}', 'n', '{root}', 'now')"


def test_no_folder_counts_none_and_creates_nothing(tmp_path: Path):
    assert (_folder(tmp_path / "data").registered(), (tmp_path / "data").exists()) == (None, False)


def test_a_folder_without_a_store_counts_none_and_creates_no_store(tmp_path: Path):
    (tmp_path / "data").mkdir()
    assert (_folder(tmp_path / "data").registered(), list((tmp_path / "data").iterdir())) == (None, [])


def test_a_migrated_store_counts_its_projects(tmp_path: Path):
    _write(tmp_path / "data" / "unlit.db", *PROJECTS, _project("a", "/r/a"), _project("b", "/r/b"), "PRAGMA user_version = 1")
    assert _folder(tmp_path / "data").registered() == 2


def test_an_empty_migrated_store_counts_zero(tmp_path: Path):
    _write(tmp_path / "data" / "unlit.db", *PROJECTS, "PRAGMA user_version = 1")
    assert _folder(tmp_path / "data").registered() == 0


def test_a_store_at_the_newest_version_without_a_projects_table_counts_zero(tmp_path: Path):
    _write(tmp_path / "data" / "unlit.db", "PRAGMA user_version = 1")
    assert _folder(tmp_path / "data").registered() == 0


def test_a_store_behind_the_newest_version_counts_none_and_is_not_migrated(tmp_path: Path):
    path = tmp_path / "data" / "unlit.db"
    _write(path, *PROJECTS, _project("a", "/r/a"))
    assert (_folder(tmp_path / "data").registered(), _plain(path, "PRAGMA user_version"),
            _plain(path, "SELECT name FROM sqlite_master WHERE type = 'table'")) == (None, [(0,)], [("projects",)])


def test_a_store_that_is_not_sqlite_counts_none(tmp_path: Path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "unlit.db").write_bytes(b"this is not a database\n" * 64)
    assert _folder(tmp_path / "data").registered() is None


def test_counting_leaves_the_journal_mode_as_it_was(tmp_path: Path):
    path = tmp_path / "data" / "unlit.db"
    _write(path, *PROJECTS, "PRAGMA user_version = 1")
    _folder(tmp_path / "data").registered()
    assert _plain(path, "PRAGMA journal_mode") == [("delete",)]


def test_erase_removes_the_folder_and_everything_in_it(tmp_path: Path):
    folder = tmp_path / "data"
    (folder / "docs").mkdir(parents=True)
    for name in ("unlit.db", "unlit.db-wal", "unlit.db-shm", "docs/d1.md"):
        (folder / name).write_bytes(b"x")
    _folder(folder).erase()
    assert (folder.exists(), tmp_path.exists()) == (False, True)


def test_erase_of_an_absent_folder_does_nothing(tmp_path: Path):
    _folder(tmp_path / "data").erase()
    assert list(tmp_path.iterdir()) == []


def test_erase_closes_the_live_connection_and_a_later_connect_opens_a_fresh_store(tmp_path: Path):
    folder = tmp_path / "data"
    store = SqliteClient(folder / "unlit.db", (Migration(1, PROJECTS),))
    with store.connect() as before:
        before.execute(_project("a", "/r/a"))
        before.commit()
    LocalDataFolder(store, LocalFiles(), folder).erase()
    with store.connect() as after:
        assert (after is before, after.execute("SELECT COUNT(*) FROM projects").fetchone()[0]) == (False, 0)
