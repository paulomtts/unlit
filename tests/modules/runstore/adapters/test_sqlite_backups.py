import errno
import os
import shutil
import sqlite3
import threading
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import SqliteClient
from unlit.infra.sql.opening import live_reader_uri
from unlit.infra.sql.transactions import immediate
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.adapters.sqlite_backups import SqliteBackups
from unlit.modules.runstore.domain.backup_copy import BackupCopy
from unlit.modules.runstore.domain.errors import BackupRefusedError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.store_layout import StoreLayout

NOW = datetime(2026, 10, 7, 9, 0, tzinfo=UTC)

TS = "2026-10-07T12:00:00Z"

RUN = "run-a"


def _layout(tmp: Path) -> StoreLayout:
    return StoreLayout(tmp / "data")


def _backups(tmp: Path, database: RunsDatabase | None = None) -> SqliteBackups:
    """The adapter over `<tmp>/data`, with the real collaborators; `database` replaces the real `RunsDatabase`."""
    layout, files = _layout(tmp), LocalFiles()
    return SqliteBackups(
        database=RunsDatabase(layout.db_path, RandomIds()) if database is None else database,
        layout=layout,
        tree=LocalRunTree(layout, files),
        files=files,
    )


@dataclass(frozen=True)
class _Store:
    """The run database `path`, its writing client and the id of the project `<tmp>/repo`."""

    path: Path
    client: SqliteClient
    project_id: int

    def append(self, count: int) -> None:
        """Commit `count` events of `RUN` on the calling thread's connection, one transaction each."""
        events = DbEvents(self.client)
        for _ in range(count):
            with self.client.connect() as connection, immediate(connection):
                events.insert(project_id=self.project_id, run_id=RUN, ts=TS, kind="phase_started", payload={"n": 1}, source="live")


def _store(tmp: Path, events: int = 0) -> _Store:
    """`<tmp>/data/runs.db` made by `open_db`, the project `<tmp>/repo` registered and `events` events appended; its
    client's connection on this thread stays open."""
    path = _layout(tmp).db_path
    RunsDatabase(path, RandomIds()).open_db().close()
    client = SqliteClient(path, ())
    with client.connect() as connection:
        project_id = DbProjects(client, LocalFiles()).register(tmp / "repo", NOW)
        connection.commit()
    store = _Store(path, client, project_id)
    store.append(events)
    return store


def _closed(tmp: Path, events: int = 1) -> _Store:
    """`_store(tmp, events)` with its client closed, so no connection holds the file and no `-wal` or `-shm` is left."""
    store = _store(tmp, events)
    store.client.close()
    return store


def _out_dir(tmp: Path) -> Path:
    folder = tmp / "out"
    folder.mkdir(exist_ok=True)
    return folder


def _rows(path: Path) -> list[EventRow]:
    """Every `events` row of the database file `path`, ascending by `seq`, read on a fresh read-only connection."""
    with closing(RunsDatabase(path, RandomIds()).open_reader()) as connection:
        return DbEvents(SqliteClient(path, ())).read(connection=connection)


def _head(path: Path) -> int:
    with closing(RunsDatabase(path, RandomIds()).open_reader()) as connection:
        return DbEvents(SqliteClient(path, ())).head(connection=connection)


def _integrity(path: Path) -> str:
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute("PRAGMA integrity_check").fetchone()[0]


def _listing(folder: Path) -> list[str]:
    return sorted(entry.name for entry in folder.iterdir())


def _entries(folder: Path) -> dict[str, object]:
    """Each entry directly in `folder` with what it holds: a symlink its target, a folder `"folder"`, a file its bytes
    and its mtime; `{}` when `folder` is no folder."""
    if not folder.is_dir():
        return {}
    return {entry.name: _entry(entry) for entry in sorted(folder.iterdir())}


def _entry(path: Path) -> object:
    if path.is_symlink():
        return ("symlink", os.readlink(path))
    if path.is_dir():
        return "folder"
    return (path.read_bytes(), path.stat().st_mtime_ns)


class _OnePageThenFails(sqlite3.Connection):
    """A connection whose `backup` copies one page, notes in `copied` how many pages it has copied, then raises
    `disk I/O error`."""

    copied: list[int]

    def backup(self, target, *, pages=-1, progress=None, name="main", sleep=0.25):
        def fail(status: int, remaining: int, total: int) -> None:
            self.copied.append(total - remaining)
            raise sqlite3.OperationalError("disk I/O error")

        super().backup(target, pages=1, progress=fail)


class _FailingDatabase(RunsDatabase):
    """`RunsDatabase` whose `open_reader` is a live read-only `_OnePageThenFails` connection on `location`."""

    def __init__(self, location: Path) -> None:
        super().__init__(location, RandomIds())
        self.location = location
        self.copied: list[int] = []

    def open_reader(self) -> sqlite3.Connection:
        connection = sqlite3.connect(live_reader_uri(self.location), uri=True, factory=_OnePageThenFails)
        connection.copied = self.copied
        return connection


class _IntrudingDatabase(RunsDatabase):
    """`RunsDatabase` whose `open_reader` first writes `intruder` at `target`, then opens the real reader."""

    def __init__(self, location: Path, target: Path) -> None:
        super().__init__(location, RandomIds())
        self.target = target

    def open_reader(self) -> sqlite3.Connection:
        self.target.write_bytes(b"intruder")
        return super().open_reader()


def test_the_copy_holds_every_event_and_reports_path_and_size(tmp_path: Path):
    store = _store(tmp_path, events=5)
    out = _out_dir(tmp_path) / "copy.db"
    copy = _backups(tmp_path).take(out, NOW)
    assert (copy, _listing(out.parent)) == (BackupCopy(out, out.stat().st_size), ["copy.db"])
    assert (_rows(out), len(_rows(out)), _integrity(out)) == (_rows(store.path), 5, "ok")


def test_under_a_concurrent_writer_the_copy_is_a_consistent_prefix(tmp_path: Path):
    store = _store(tmp_path)
    out = _out_dir(tmp_path) / "copy.db"
    started, stop = threading.Event(), threading.Event()
    errors: list[BaseException] = []

    def write() -> None:
        try:
            for index in range(200):
                if stop.is_set():
                    return
                store.append(1)
                if index == 19:
                    started.set()
        except BaseException as error:
            errors.append(error)
        finally:
            store.client.close()
            started.set()

    writer = threading.Thread(target=write)
    writer.start()
    try:
        assert started.wait(timeout=10)
        before = _head(store.path)
        _backups(tmp_path).take(out, NOW)
        after = _head(store.path)
    finally:
        stop.set()
        writer.join(timeout=10)
    copied = _rows(out)
    last = copied[-1].seq
    assert (errors, _integrity(out), before <= last <= after) == ([], "ok", True)
    assert copied == [row for row in _rows(store.path) if row.seq <= last]


def test_the_copy_holds_rows_still_in_the_wal(tmp_path: Path):
    store = _store(tmp_path)
    with store.client.connect() as connection:
        connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        connection.execute("PRAGMA wal_autocheckpoint=0")
    store.append(3)
    wal = store.path.with_name(store.path.name + "-wal").stat().st_size
    naive = tmp_path / "naive.db"
    shutil.copyfile(store.path, naive)
    out = _out_dir(tmp_path) / "copy.db"
    _backups(tmp_path).take(out, NOW)
    assert (wal > 0, _rows(naive), [row.seq for row in _rows(out)]) == (True, [], [1, 2, 3])


def test_a_settled_database_is_copied(tmp_path: Path):
    store = _store(tmp_path, events=4)
    expected = _rows(store.path)
    store.client.close()
    sidecars = [suffix for suffix in ("-wal", "-shm") if store.path.with_name(store.path.name + suffix).exists()]
    out = _out_dir(tmp_path) / "copy.db"
    _backups(tmp_path).take(out, NOW)
    assert (sidecars, _listing(out.parent)) == ([], ["copy.db"])
    assert (_integrity(out), _rows(out)) == ("ok", expected)


def test_a_copy_that_fails_leaves_no_temporary_file(tmp_path: Path):
    store = _store(tmp_path, events=50)
    out = _out_dir(tmp_path) / "copy.db"
    database = _FailingDatabase(store.path)
    with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
        _backups(tmp_path, database).take(out, NOW)
    assert (database.copied, _listing(out.parent)) == ([1], [])


def _relative(tmp: Path) -> tuple[Path, Path]:
    written = _out_dir(tmp) / "copy.db"
    return Path(os.path.relpath(written)), written


def _dotdot(tmp: Path) -> tuple[Path, Path]:
    (_out_dir(tmp) / "a").mkdir()
    return tmp / "out" / "a" / ".." / "copy.db", tmp / "out" / "copy.db"


def _through_a_symlinked_folder(tmp: Path) -> tuple[Path, Path]:
    (_out_dir(tmp) / "real").mkdir()
    (tmp / "out" / "link").symlink_to(tmp / "out" / "real")
    return tmp / "out" / "link" / "copy.db", tmp / "out" / "real" / "copy.db"


@pytest.mark.parametrize("given", [
    pytest.param(_relative, id="relative"),
    pytest.param(_dotdot, id="dotdot-kept"),
    pytest.param(_through_a_symlinked_folder, id="through-a-symlinked-folder"),
])
def test_the_target_is_made_absolute_and_symlinks_are_not_followed(tmp_path: Path, given):
    _closed(tmp_path)
    out, written = given(tmp_path)
    copy = _backups(tmp_path).take(out, NOW)
    tail = Path(*copy.path.parts[len(copy.path.parts) - len(out.parts):])
    assert (copy.path.is_absolute(), tail) == (True, out)
    assert (os.path.samefile(copy.path, written), copy.size_bytes) == (True, written.stat().st_size)


def test_the_default_target_is_stamped_under_backups(tmp_path: Path):
    _closed(tmp_path)
    copy = _backups(tmp_path).take(None, NOW)
    expected = tmp_path / "data" / "backups" / "unlit-20261007T090000Z.db"
    assert (copy.path, expected.is_file(), _listing(expected.parent)) == (expected, True, [expected.name])


@pytest.mark.parametrize("statements, query, expected", [
    pytest.param(
        ("CREATE TABLE kept (value TEXT)", "INSERT INTO kept VALUES ('before')"), "SELECT value FROM kept", [("before",)],
        id="foreign-table",
    ),
    pytest.param(
        ("CREATE TABLE kept (value TEXT)", "PRAGMA user_version = 1000"), "PRAGMA user_version", [(1000,)],
        id="newer-schema",
    ),
])
def test_a_database_of_any_schema_is_copied_as_it_is(tmp_path: Path, statements, query, expected):
    path = _layout(tmp_path).db_path
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        for statement in statements:
            connection.execute(statement)
        connection.commit()
    out = _out_dir(tmp_path) / "copy.db"
    _backups(tmp_path).take(out, NOW)
    with closing(sqlite3.connect(out)) as connection:
        assert connection.execute(query).fetchall() == expected


@dataclass(frozen=True)
class _Refusal:
    """What a refused `take` is given (`out`), what it must raise (`reason`, `path`), the folder whose entries must not
    change (`watched`), and the paths that must still not exist after it (`absent`)."""

    out: Path | None
    reason: str
    path: Path
    watched: Path
    absent: tuple[Path, ...] = ()


def _existing_target(tmp: Path) -> _Refusal:
    _closed(tmp)
    out = _out_dir(tmp) / "copy.db"
    out.write_bytes(b"precious")
    return _Refusal(out, "target_exists", out, out.parent)


def _dangling_symlink(tmp: Path) -> _Refusal:
    _closed(tmp)
    out = _out_dir(tmp) / "copy.db"
    out.symlink_to(tmp / "out" / "nowhere.db")
    return _Refusal(out, "target_exists", out, out.parent)


def _runs_db_itself(tmp: Path) -> _Refusal:
    store = _closed(tmp, events=2)
    return _Refusal(store.path, "target_exists", store.path, store.path.parent)


def _missing_target_dir(tmp: Path) -> _Refusal:
    _closed(tmp)
    out = tmp / "missing" / "copy.db"
    return _Refusal(out, "no_target_dir", out, tmp, (tmp / "missing",))


def _target_dir_is_a_file(tmp: Path) -> _Refusal:
    _closed(tmp)
    blocker = tmp / "blocker"
    blocker.write_bytes(b"file")
    return _Refusal(blocker / "copy.db", "no_target_dir", blocker / "copy.db", tmp)


def _second_default_same_second(tmp: Path) -> _Refusal:
    _closed(tmp)
    first = _backups(tmp).take(None, NOW)
    return _Refusal(None, "target_exists", first.path, first.path.parent)


def _no_database(out: str | None):
    def given(tmp: Path) -> _Refusal:
        target = None if out is None else tmp / out
        return _Refusal(target, "no_database", _layout(tmp).db_path, tmp, (tmp / "data", tmp / "missing"))
    return given


@pytest.mark.parametrize("given", [
    pytest.param(_existing_target, id="existing-target"),
    pytest.param(_dangling_symlink, id="dangling-symlink"),
    pytest.param(_runs_db_itself, id="runs-db-itself"),
    pytest.param(_missing_target_dir, id="missing-target-dir"),
    pytest.param(_target_dir_is_a_file, id="target-dir-is-a-file"),
    pytest.param(_second_default_same_second, id="second-default-same-second"),
    pytest.param(_no_database("copy.db"), id="no-database-explicit"),
    pytest.param(_no_database(None), id="no-database-default"),
    pytest.param(_no_database("missing/copy.db"), id="no-database-missing-out-dir"),
])
def test_refusals(tmp_path: Path, given):
    refusal = given(tmp_path)
    before = _entries(refusal.watched)
    with pytest.raises(BackupRefusedError) as refused:
        _backups(tmp_path).take(refusal.out, NOW)
    error = refused.value
    assert (error.reason, error.path, str(error).endswith("; nothing has been written")) == (refusal.reason, refusal.path, True)
    assert (_entries(refusal.watched), [path for path in refusal.absent if os.path.lexists(path)]) == (before, [])


def test_a_target_created_while_copying_is_refused(tmp_path: Path):
    store = _closed(tmp_path)
    out = _out_dir(tmp_path) / "copy.db"
    with pytest.raises(BackupRefusedError) as refused:
        _backups(tmp_path, _IntrudingDatabase(store.path, out)).take(out, NOW)
    assert (refused.value.reason, refused.value.path, out.read_bytes(), _listing(out.parent)) == (
        "target_exists", out, b"intruder", ["copy.db"]
    )


def _without_hard_links(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(source, destination, **options):
        raise PermissionError(errno.EPERM, "Operation not permitted")

    monkeypatch.setattr(os, "link", refuse)


def test_a_copy_on_a_filesystem_without_hard_links_still_lands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    store = _store(tmp_path, events=5)
    out = _out_dir(tmp_path) / "copy.db"
    _without_hard_links(monkeypatch)
    _backups(tmp_path).take(out, NOW)
    assert (_listing(out.parent), _integrity(out), _rows(out)) == (["copy.db"], "ok", _rows(store.path))


def test_a_target_created_while_copying_is_refused_without_hard_links(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    store = _closed(tmp_path)
    out = _out_dir(tmp_path) / "copy.db"
    _without_hard_links(monkeypatch)
    with pytest.raises(BackupRefusedError) as refused:
        _backups(tmp_path, _IntrudingDatabase(store.path, out)).take(out, NOW)
    assert (refused.value.reason, out.read_bytes(), _listing(out.parent)) == ("target_exists", b"intruder", ["copy.db"])


def _set_aside(database: Path, aside: Path) -> None:
    """Move `database` and whichever of its `-wal` and `-shm` exist into the folder `aside`."""
    aside.mkdir()
    for name in (database.name, database.name + "-wal", database.name + "-shm"):
        if database.with_name(name).exists():
            database.with_name(name).rename(aside / name)


def test_the_documented_restore_keeps_store_id_and_rolls_head_back(tmp_path: Path):
    store = _store(tmp_path, events=3)
    with store.client.connect() as connection:
        original_id = RunsDatabase.store_id(connection)
    backed_up_head = _head(store.path)
    copy = _backups(tmp_path).take(_out_dir(tmp_path) / "unlit-backup.db", NOW)
    store.append(2)
    grown_head = _head(store.path)
    store.client.close()
    _set_aside(store.path, tmp_path / "aside")
    shutil.copyfile(copy.path, store.path)
    with closing(RunsDatabase(store.path, RandomIds()).open_db()) as restored:
        restored_id, restored_head = RunsDatabase.store_id(restored), DbEvents(store.client).head(connection=restored)
    reopened = _store_on(store.path, store.project_id)
    reopened.append(1)
    reopened.client.close()
    assert (original_id is not None, restored_id, grown_head, restored_head) == (True, original_id, backed_up_head + 2, backed_up_head)
    assert (_rows(store.path)[-1].seq, backed_up_head + 1 in [row.seq for row in _rows(tmp_path / "aside" / "runs.db")]) == (
        backed_up_head + 1, True
    )


def _store_on(path: Path, project_id: int) -> _Store:
    return _Store(path, SqliteClient(path, ()), project_id)
