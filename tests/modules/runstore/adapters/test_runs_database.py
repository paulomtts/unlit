import json
import re
import sqlite3
import threading
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path

import pytest

from unlit.infra.ids import RandomIds
from unlit.infra.sql.opening import enable_wal
from unlit.infra.sql.tables.events import EVENTS
from unlit.infra.sql.transactions import immediate, read_snapshot
from unlit.modules.runstore.adapters.runs_database import (
    BUSY_TIMEOUT_SECONDS,
    SCHEMA,
    SCHEMA_VERSION,
    STORE_ID_KEY,
    RunsDatabase,
)
from unlit.modules.runstore.domain.errors import (
    RefusedValueError,
    StoreBusyError,
    StoreColumnsError,
    StoreReadError,
    StoreSchemaError,
)

RUN_ID = "run-2026-09-23-01"

_STAMP = "2026-10-07T12:00:00+00:00"

_PROJECT_TABLES = (
    "runs",
    "stories",
    "subtasks",
    "phases",
    "attempts",
    "checkpoints",
    "checkpoint_floors",
    "run_controls",
    "run_leases",
    "run_claims",
    "board_comments",
)

_MINIMAL_ROWS: dict[str, dict[str, object]] = {
    "runs": {
        "id": RUN_ID,
        "workflow": "milestone",
        "repo_dir": "/repo",
        "base_branch": "main",
        "branch_prefix": "m1/",
        "status": "started",
        "config": "{}",
    },
    "stories": {"run_id": RUN_ID, "card_id": "c1", "title": "t", "level": 0, "status": "pending", "position": 0},
    "subtasks": {
        "run_id": RUN_ID,
        "story_id": "s1",
        "card_id": "c1",
        "branch": "b",
        "base_branch": "main",
        "status": "pending",
        "position": 0,
    },
    "phases": {
        "run_id": RUN_ID,
        "story_id": "s1",
        "card_id": "c1",
        "name": "spec",
        "kind": "agent",
        "status": "pending",
        "position": 0,
    },
    "attempts": {
        "run_id": RUN_ID,
        "story_id": "s1",
        "card_id": "c1",
        "phase": "spec",
        "n": 1,
        "status": "started",
        "dispatch": "{}",
    },
    "checkpoints": {
        "run_id": RUN_ID,
        "card_id": "c1",
        "seq": 0,
        "workflow": "task",
        "digest": "d",
        "reason": "turn",
        "agent": "{}",
        "saved_at": _STAMP,
    },
    "checkpoint_floors": {
        "run_id": RUN_ID,
        "card_id": "c1",
        "seq": 0,
        "phase": "spec",
        "loop": 0,
        "source_run": RUN_ID,
        "floor": 0,
    },
    "run_controls": {"run_id": RUN_ID, "seq": 0, "lease": "t1", "command": "pause", "requested_at": _STAMP},
    "run_leases": {
        "run_id": RUN_ID,
        "token": "t1",
        "pid": 1,
        "host": "h",
        "acquired_at": _STAMP,
        "heartbeat_at": _STAMP,
        "accepting": 1,
    },
    "run_claims": {"key": "card:c1", "run_id": RUN_ID, "token": "t1", "claimed_at": _STAMP},
    "board_comments": {
        "run_id": RUN_ID,
        "card_id": "c1",
        "key": "k1",
        "body": "b",
        "state": "pending",
        "created_at": _STAMP,
    },
}

_EVENT_ROW: dict[str, object] = {
    "run_id": RUN_ID,
    "run_seq": 1,
    "ts": _STAMP,
    "kind": "run_upsert",
    "payload": "{}",
    "source": "live",
}

_ACCEPTED: dict[str, dict[str, object]] = {**_MINIMAL_ROWS, "events": _EVENT_ROW}

_EVENTS_OBJECTS = [
    ("index", "events_kind_seq"),
    ("index", "events_project_seq"),
    ("index", "events_run_seq"),
    ("index", "sqlite_autoindex_events_1"),
    ("table", "events"),
    ("trigger", "events_no_delete"),
    ("trigger", "events_no_update"),
]


class _Clock:
    def __init__(self, on_first_sleep: Callable[[], object] = lambda: None) -> None:
        self.now = 0.0
        self.pauses: list[float] = []
        self._on_first_sleep = on_first_sleep

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        if not self.pauses:
            self._on_first_sleep()
        self.pauses.append(seconds)
        self.now += seconds


def _path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "runs.db"


def _db(path: Path, clock: _Clock | None = None) -> RunsDatabase:
    if clock is None:
        return RunsDatabase(path, RandomIds())
    return RunsDatabase(path, RandomIds(), clock.monotonic, clock.sleep)


def _insert(connection: sqlite3.Connection, table: str, row: dict[str, object]) -> None:
    columns = ", ".join(row)
    marks = ", ".join("?" for _ in row)
    connection.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", tuple(row.values()))


def _project(connection: sqlite3.Connection, repo_dir: str = "/repo") -> int:
    return connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (repo_dir, _STAMP)).lastrowid


def _hold_reserved(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    holder = sqlite3.connect(path, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")
    return holder


def _write_plain(path: Path) -> None:
    with closing(sqlite3.connect(path)) as writer:
        writer.execute("CREATE TABLE t (x)")
        writer.commit()


def _journal_mode(connection: sqlite3.Connection) -> str:
    return connection.execute("PRAGMA journal_mode").fetchone()[0]


def _count(connection: sqlite3.Connection, table: str) -> int:
    return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def _columns(connection: sqlite3.Connection, table: str) -> list[str]:
    return [row[1] for row in connection.execute(f"PRAGMA table_info({table})")]


def _column_info(connection: sqlite3.Connection, table: str, column: str) -> tuple[str, int, int]:
    rows = {row[1]: (row[2], row[3], row[5]) for row in connection.execute(f"PRAGMA table_info({table})")}
    return rows[column]


def _first_column(connection: sqlite3.Connection, table: str) -> tuple[str, str, int]:
    row = connection.execute(f"PRAGMA table_info({table})").fetchall()[0]
    return (row["name"], row["type"], row["notnull"])


def _references(connection: sqlite3.Connection, table: str) -> list[tuple[str, str, str]]:
    return [(row["from"], row["table"], row["to"]) for row in connection.execute(f"PRAGMA foreign_key_list({table})")]


def _key_columns(connection: sqlite3.Connection, table: str) -> dict[str, int]:
    return {row["name"]: row["pk"] for row in connection.execute(f"PRAGMA table_info({table})") if row["pk"]}


def _rows(connection: sqlite3.Connection, table: str) -> list[tuple]:
    return [tuple(row) for row in connection.execute(f"SELECT * FROM {table}")]


def _column_rows(connection: sqlite3.Connection, table: str) -> list[tuple]:
    return [
        (row["name"], row["type"], row["notnull"], row["dflt_value"], row["pk"])
        for row in connection.execute(f"PRAGMA table_info({table})")
    ]


def _index_columns(connection: sqlite3.Connection, table: str) -> dict[str, list[str]]:
    return {
        row["name"]: [column["name"] for column in connection.execute(f"PRAGMA index_info({row['name']})")]
        for row in connection.execute(f"PRAGMA index_list({table})")
    }


def _events_objects(connection: sqlite3.Connection) -> list[tuple[str, str]]:
    return [
        (row["type"], row["name"])
        for row in connection.execute("SELECT type, name FROM sqlite_master WHERE tbl_name = 'events' ORDER BY type, name")
    ]


def _write_without_events(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as built:
        for statement in SCHEMA[: -len(EVENTS)]:
            built.execute(statement)
        built.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", ("/kept", _STAMP))
        built.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        built.commit()



def _in_worker(job: Callable[[], object]) -> object:
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(job).result()


_HEX_ID = re.compile(r"[0-9a-f]{32}")


def _user_version(path: Path) -> int:
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute("PRAGMA user_version").fetchone()[0]


def _store_id_rows(path: Path) -> list[str]:
    with closing(sqlite3.connect(path)) as connection:
        return [row[0] for row in connection.execute("SELECT value FROM meta WHERE key = ?", (STORE_ID_KEY,))]


def _tables(path: Path) -> list[str]:
    with closing(sqlite3.connect(path)) as connection:
        return [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]


@contextmanager
def _unwritable(folder: Path) -> Iterator[None]:
    """`folder` allows no file to be created or removed until the block ends."""
    folder.chmod(0o500)
    try:
        yield
    finally:
        folder.chmod(0o700)


def _listing(folder: Path) -> dict[str, bytes | None]:
    if not folder.exists():
        return {}
    return {
        str(entry.relative_to(folder)): entry.read_bytes() if entry.is_file() else None for entry in sorted(folder.rglob("*"))
    }


def _write_newer(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as built:
        built.execute("CREATE TABLE sentinel (x)")
        built.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
        built.commit()


def _write_current(path: Path, stamped: bool, existing_id: str | None = None, repo_dirs: tuple[str, ...] = ()) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as built:
        for statement in SCHEMA:
            built.execute(statement)
        built.executemany("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", [(repo, _STAMP) for repo in repo_dirs])
        built.executemany(
            "INSERT INTO meta (key, value) VALUES (?, ?)", [] if existing_id is None else [(STORE_ID_KEY, existing_id)]
        )
        built.execute(f"PRAGMA user_version = {SCHEMA_VERSION if stamped else 0}")
        built.commit()


def _read_store_id(open_connection: Callable[[], sqlite3.Connection]) -> str | None:
    with closing(open_connection()) as connection:
        return RunsDatabase.store_id(connection)


def _first_open(database: RunsDatabase, barrier: threading.Barrier) -> str | None:
    barrier.wait(timeout=10)
    return _read_store_id(database.open_db)


def _race_first_opens(database: RunsDatabase, racers: int) -> list[str | None]:
    barrier = threading.Barrier(racers)
    with ThreadPoolExecutor(max_workers=racers) as pool:
        return list(pool.map(lambda _: _first_open(database, barrier), range(racers)))


def _repo_dirs(connection: sqlite3.Connection) -> list[str]:
    return [row["repo_dir"] for row in connection.execute("SELECT repo_dir FROM projects")]


_ALL_TABLES = ("projects", *_PROJECT_TABLES, "meta", "events")


def _counts(connection: sqlite3.Connection) -> dict[str, int]:
    return {table: _count(connection, table) for table in _ALL_TABLES}


def _sidecars(path: Path) -> list[str]:
    return sorted(entry.name for entry in path.parent.glob(f"{path.name}-*"))


def _meta_keys(connection: sqlite3.Connection) -> set[str]:
    return {row["key"] for row in connection.execute("SELECT key FROM meta")}


def _drop_column(path: Path, table: str, column: str) -> None:
    with closing(sqlite3.connect(path)) as connection:
        connection.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
        connection.commit()


def _head(connection: sqlite3.Connection) -> int:
    return connection.execute("SELECT COALESCE(MAX(seq), 0) FROM events").fetchone()[0]


def _begin_immediate_refusal(connection: sqlite3.Connection) -> sqlite3.OperationalError | None:
    try:
        connection.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as error:
        return error
    connection.rollback()
    return None


def _insert_then_raise(connection: sqlite3.Connection, error: BaseException) -> None:
    with immediate(connection):
        _project(connection)
        raise error


def _refused_write(writer: sqlite3.Connection, holder: sqlite3.Connection) -> sqlite3.OperationalError | None:
    holder.execute("BEGIN IMMEDIATE")
    try:
        with immediate(writer):
            _project(writer, "/refused")
    except sqlite3.OperationalError as error:
        return error
    finally:
        holder.rollback()
    return None


def _append_event(writer: sqlite3.Connection, project_id: int) -> int:
    with immediate(writer):
        seq = writer.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
            " VALUES (?, ?, ?, ?, 'run_upsert', '{}', 'live')",
            (project_id, RUN_ID, _head(writer) + 1, _STAMP),
        ).lastrowid
    return seq


def _live_writer(path: Path) -> tuple[sqlite3.Connection, int]:
    writer = _db(path).open_db()
    project_id = _project(writer)
    writer.commit()
    _append_event(writer, project_id)
    return writer, project_id


def _count_events(connection: sqlite3.Connection) -> int:
    return _count(connection, "events")


def _read_then_raise(connection: sqlite3.Connection, error: BaseException) -> None:
    with read_snapshot(connection):
        _head(connection)
        raise error


def _snapshot_marking(connection: sqlite3.Connection, ran: list[bool]) -> None:
    with read_snapshot(connection):
        ran.append(True)


def _read_a_missing_table_in_a_snapshot(connection: sqlite3.Connection) -> None:
    with read_snapshot(connection):
        connection.execute("SELECT * FROM no_such_table")


def test_open_db_creates_runs_db_in_wal_mode_and_no_projects_folder(tmp_path: Path):
    path = _path(tmp_path)
    existed_before = path.parent.exists()
    with closing(_db(path).open_db()) as connection:
        mode = _journal_mode(connection)
    assert (existed_before, path.is_file(), mode, (path.parent / "projects").exists()) == (False, True, "wal", False)


def test_two_openers_of_one_file_share_rows(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_db(path).open_db()) as first, closing(_db(path).open_db()) as second:
        project_id = _project(first)
        first.commit()
        seen = second.execute("SELECT id FROM projects WHERE repo_dir = '/repo'").fetchone()[0]
    assert seen == project_id


def test_the_connection_works_from_another_thread_with_a_30_s_busy_timeout(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        counted = _in_worker(lambda: _count(connection, "runs"))
        timeout = connection.execute("PRAGMA busy_timeout").fetchone()[0]
        mode = _journal_mode(connection)
    assert (counted, timeout, mode) == (0, int(BUSY_TIMEOUT_SECONDS * 1000), "wal")


def test_open_db_waits_out_a_lock_held_before_wal(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_hold_reserved(path)) as holder:
        clock = _Clock(on_first_sleep=holder.close)
        with closing(_db(path, clock).open_db()) as connection:
            seen = (clock.pauses, _journal_mode(connection), _count(connection, "runs"))
    assert seen == ([0.05], "wal", 0)


def test_open_db_gives_up_at_the_deadline_with_the_lock_error(tmp_path: Path):
    path = _path(tmp_path)
    clock = _Clock()
    with closing(_hold_reserved(path)), pytest.raises(sqlite3.OperationalError, match="database is locked"):
        _db(path, clock).open_db()
    assert (clock.pauses[:6], max(clock.pauses), sum(clock.pauses)) == (
        [0.05, 0.1, 0.2, 0.4, 0.5, 0.5],
        0.5,
        pytest.approx(30.0),
    )


def test_a_file_that_is_not_sqlite_raises_at_once(tmp_path: Path):
    path = _path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_bytes(b"not a database" * 200)
    clock = _Clock()
    with pytest.raises(sqlite3.DatabaseError, match="file is not a database"):
        _db(path, clock).open_db()
    assert clock.pauses == []


def test_enable_wal_does_not_retry_another_operational_error(tmp_path: Path):
    path = tmp_path / "ro.db"
    _write_plain(path)
    clock = _Clock()
    reader = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    with closing(reader), pytest.raises(sqlite3.OperationalError, match="readonly database"):
        enable_wal(reader, 2.0, clock.monotonic, clock.sleep)
    assert clock.pauses == []


def test_open_db_does_not_pause_when_nothing_holds_a_lock(tmp_path: Path):
    clock = _Clock()
    with closing(_db(_path(tmp_path), clock).open_db()) as connection:
        mode = _journal_mode(connection)
    assert (mode, clock.pauses) == ("wal", [])


def test_a_file_where_the_data_folder_must_be_raises_oserror(tmp_path: Path):
    (tmp_path / "data").write_bytes(b"in the way")
    with pytest.raises(OSError, match="File exists"):
        _db(_path(tmp_path)).open_db()
    assert (tmp_path / "data").read_bytes() == b"in the way"


@pytest.mark.parametrize("table, columns", [
    pytest.param("projects", ["id", "repo_dir", "created_at"], id="projects has its three columns"),
    pytest.param(
        "runs",
        ["project_id", "id", "workflow", "repo_dir", "base_branch", "branch_prefix", "status", "started_at", "config",
         "milestone_id"],
        id="runs ends in milestone_id",
    ),
    pytest.param(
        "stories",
        ["project_id", "run_id", "card_id", "title", "level", "status", "tip_branch", "position"],
        id="stories has am's columns in order",
    ),
    pytest.param(
        "subtasks",
        ["project_id", "run_id", "story_id", "card_id", "branch", "base_branch", "status", "worktree_path", "position"],
        id="subtasks has am's columns in order",
    ),
    pytest.param(
        "phases",
        ["project_id", "run_id", "story_id", "card_id", "name", "kind", "status", "started_at", "ended_at", "position",
         "detail"],
        id="phases ends in detail",
    ),
    pytest.param(
        "attempts",
        ["project_id", "run_id", "story_id", "card_id", "phase", "n", "status", "exit_code", "duration", "prompt_path",
         "result_path", "stdout_path", "dispatch"],
        id="attempts has am's columns in order and no token or cost columns",
    ),
    pytest.param(
        "checkpoints",
        ["project_id", "run_id", "card_id", "seq", "workflow", "digest", "reason", "agent", "saved_at"],
        id="checkpoints has am's columns in order",
    ),
    pytest.param(
        "checkpoint_floors",
        ["project_id", "run_id", "card_id", "seq", "phase", "loop", "source_run", "floor"],
        id="checkpoint_floors has am's columns in order",
    ),
    pytest.param(
        "run_controls",
        ["project_id", "run_id", "seq", "lease", "command", "requested_at", "handled_at"],
        id="run_controls has am's columns in order",
    ),
    pytest.param(
        "run_leases",
        ["project_id", "run_id", "token", "pid", "host", "acquired_at", "heartbeat_at", "accepting"],
        id="run_leases has am's columns in order",
    ),
    pytest.param(
        "run_claims",
        ["project_id", "key", "run_id", "token", "claimed_at"],
        id="run_claims has am's columns in order",
    ),
    pytest.param(
        "board_comments",
        ["project_id", "run_id", "card_id", "key", "body", "state", "comment_id", "failed_attempts", "created_at",
         "posted_at"],
        id="board_comments has am's columns in order",
    ),
    pytest.param("meta", ["key", "value"], id="meta is a key and a value"),
    pytest.param(
        "events",
        ["seq", "project_id", "run_id", "run_seq", "ts", "kind", "story_id", "card_id", "phase", "attempt", "schema",
         "payload", "source"],
        id="events has seq first and project_id second",
    ),
])
def test_each_table_has_ams_columns_in_order(tmp_path: Path, table: str, columns: list[str]):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = _columns(connection, table)
    assert found == columns


@pytest.mark.parametrize("table, column, info", [
    pytest.param("projects", "id", ("INTEGER", 0, 1), id="projects.id is the integer primary key"),
    pytest.param("projects", "repo_dir", ("TEXT", 1, 0), id="projects.repo_dir is text, not null"),
    pytest.param("projects", "created_at", ("TEXT", 1, 0), id="projects.created_at is text, not null"),
    pytest.param("meta", "key", ("TEXT", 0, 1), id="meta.key is the text primary key"),
    pytest.param("meta", "value", ("TEXT", 1, 0), id="meta.value is text, not null"),
])
def test_the_projects_and_meta_columns_keep_their_types(tmp_path: Path, table: str, column: str, info: tuple):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = _column_info(connection, table, column)
    assert found == info


def test_projects_repo_dir_is_unique(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        _project(connection, "/a")
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            _project(connection, "/a")


def test_reopening_keeps_the_rows(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_db(path).open_db()) as first:
        project_id = _project(first)
        _insert(first, "runs", {"project_id": project_id, **_MINIMAL_ROWS["runs"]})
        first.commit()
    with closing(_db(path).open_db()) as second:
        rows = [tuple(row) for row in second.execute("SELECT project_id, id, workflow FROM runs")]
    assert rows == [(project_id, RUN_ID, "milestone")]


@pytest.mark.parametrize(
    "table",
    [pytest.param(table, id=f"{table} starts with a not-null project_id that references projects") for table in _PROJECT_TABLES],
)
def test_every_project_table_has_a_not_null_project_id_first(tmp_path: Path, table: str):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = (_first_column(connection, table), _references(connection, table))
    assert found == (("project_id", "INTEGER", 1), [("project_id", "projects", "id")])


@pytest.mark.parametrize(
    "table",
    [pytest.param(table, id=f"a {table} row without a project_id is refused") for table in _PROJECT_TABLES],
)
def test_a_row_without_project_id_is_refused(tmp_path: Path, table: str):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        with pytest.raises(sqlite3.IntegrityError, match=f"NOT NULL constraint failed: {table}.project_id"):
            _insert(connection, table, _MINIMAL_ROWS[table])
        _insert(connection, table, {"project_id": _project(connection), **_MINIMAL_ROWS[table]})
        count = _count(connection, table)
    assert count == 1


@pytest.mark.parametrize("table", [
    pytest.param("run_claims", id="a claim is keyed by project and key"),
    pytest.param("board_comments", id="a board comment is keyed by project and key"),
])
def test_claims_and_comments_are_keyed_by_project_and_key(tmp_path: Path, table: str):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        key_columns = _key_columns(connection, table)
        mine, theirs = _project(connection, "/mine"), _project(connection, "/theirs")
        _insert(connection, table, {"project_id": mine, **_MINIMAL_ROWS[table]})
        _insert(connection, table, {"project_id": theirs, **_MINIMAL_ROWS[table]})
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            _insert(connection, table, {"project_id": mine, **_MINIMAL_ROWS[table]})
        count = _count(connection, table)
    assert (key_columns, count) == ({"project_id": 1, "key": 2}, 2)


@pytest.mark.parametrize("statement", [
    pytest.param("UPDATE events SET kind = 'changed'", id="an event cannot be updated"),
    pytest.param("DELETE FROM events", id="an event cannot be deleted"),
])
def test_events_are_append_only(tmp_path: Path, statement: str):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        _insert(connection, "events", {"project_id": _project(connection), **_EVENT_ROW})
        before = _rows(connection, "events")
        with pytest.raises(sqlite3.IntegrityError, match="events are append-only"):
            connection.execute(statement)
        after = _rows(connection, "events")
    assert (len(before), after) == (1, before)


def test_the_event_indexes_exist(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        indexes = [
            tuple(row)
            for row in connection.execute(
                "SELECT name, tbl_name FROM sqlite_master WHERE type = 'index' AND name LIKE 'events%' ORDER BY name"
            )
        ]
    assert indexes == [("events_kind_seq", "events"), ("events_project_seq", "events"), ("events_run_seq", "events")]


def _kind_index(connection: sqlite3.Connection) -> list[tuple[str, str, str]]:
    return [tuple(row) for row in connection.execute("SELECT type, name, tbl_name FROM sqlite_master WHERE name = 'events_kind_seq'")]


def _made_before_the_kind_index(path: Path) -> list[tuple[str, str, str]]:
    with closing(_db(path).open_db()) as connection:
        connection.execute("DROP INDEX events_kind_seq")
        connection.commit()
        return _kind_index(connection)


@pytest.mark.parametrize("given", [
    pytest.param(lambda path: [], id="a new file gains the index"),
    pytest.param(_made_before_the_kind_index, id="a stamped file made before the index gains it"),
])
def test_the_events_have_an_index_by_kind(tmp_path: Path, given: Callable[[Path], list[tuple[str, str, str]]]) -> None:
    path = _path(tmp_path)
    before = given(path)
    with closing(_db(path).open_db()) as connection:
        found = _kind_index(connection)
    assert (before, found, _user_version(path)) == ([], [("index", "events_kind_seq", "events")], SCHEMA_VERSION)


def test_the_events_columns_keep_ams_types_and_reference_projects(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = (_column_rows(connection, "events"), _references(connection, "events"))
    assert found == (
        [
            ("seq", "INTEGER", 0, None, 1),
            ("project_id", "INTEGER", 1, None, 0),
            ("run_id", "TEXT", 1, None, 0),
            ("run_seq", "INTEGER", 1, None, 0),
            ("ts", "TEXT", 1, None, 0),
            ("kind", "TEXT", 1, None, 0),
            ("story_id", "TEXT", 0, None, 0),
            ("card_id", "TEXT", 0, None, 0),
            ("phase", "TEXT", 0, None, 0),
            ("attempt", "INTEGER", 0, None, 0),
            ("schema", "INTEGER", 1, "1", 0),
            ("payload", "TEXT", 1, None, 0),
            ("source", "TEXT", 1, None, 0),
        ],
        [("project_id", "projects", "id")],
    )


def test_the_event_indexes_cover_run_and_project_by_seq(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = _index_columns(connection, "events")
    assert found == {
        "events_run_seq": ["run_id", "seq"],
        "events_project_seq": ["project_id", "seq"],
        "events_kind_seq": ["kind", "seq"],
        "sqlite_autoindex_events_1": ["run_id", "run_seq"],
    }


def test_an_update_or_delete_matching_no_event_is_not_an_error(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        _insert(connection, "events", {"project_id": _project(connection), **_EVENT_ROW})
        connection.commit()
        connection.execute("UPDATE events SET kind = 'x' WHERE seq = -1")
        connection.execute("DELETE FROM events WHERE seq = -1")
        connection.commit()
        count = _count(connection, "events")
    assert count == 1


def test_the_append_only_triggers_hold_on_another_connection(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_db(path).open_db()) as first, closing(_db(path).open_db()) as other:
        _insert(first, "events", {"project_id": _project(first), **_EVENT_ROW})
        first.commit()
        before = _rows(other, "events")
        with pytest.raises(sqlite3.IntegrityError, match="^events are append-only$"):
            other.execute("UPDATE events SET payload = '{\"x\": 1}'")
        other.rollback()
        with pytest.raises(sqlite3.IntegrityError, match="^events are append-only$"):
            other.execute("DELETE FROM events")
        other.rollback()
        after = _rows(other, "events")
    assert (len(before), after) == (1, before)


def test_reopening_keeps_one_events_table_its_indexes_and_triggers(tmp_path: Path):
    path = _path(tmp_path)
    _db(path).open_db().close()
    with closing(_db(path).open_db()) as connection:
        found = _events_objects(connection)
    assert found == _EVENTS_OBJECTS


@pytest.mark.parametrize("opener", [
    pytest.param(RunsDatabase.open_db, id="open_db adds events to a stamped file without it"),
    pytest.param(RunsDatabase.open_db_for_reading, id="open_db_for_reading adds events to a stamped file without it"),
])
def test_a_stamped_file_without_events_gains_it(tmp_path: Path, opener: Callable[[RunsDatabase], sqlite3.Connection]):
    path = _path(tmp_path)
    _write_without_events(path)
    before = "events" in _tables(path)
    with closing(opener(_db(path))) as connection:
        found = (_events_objects(connection), _repo_dirs(connection))
    assert (before, found, _user_version(path)) == (False, (_EVENTS_OBJECTS, ["/kept"]), SCHEMA_VERSION)



@pytest.mark.parametrize("table, column, value", [
    pytest.param("checkpoints", "reason", "other", id="a checkpoint reason outside the four is refused"),
    pytest.param("checkpoint_floors", "floor", -1, id="a negative checkpoint floor is refused"),
    pytest.param("run_controls", "command", "stop", id="a control command other than pause or cancel is refused"),
    pytest.param("board_comments", "state", "gone", id="a comment state outside the three is refused"),
    pytest.param("events", "source", "other", id="an event source other than live or imported is refused"),
])
def test_check_constraints_refuse_unknown_values(tmp_path: Path, table: str, column: str, value: object):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        row = {"project_id": _project(connection), **_ACCEPTED[table], column: value}
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            _insert(connection, table, row)


def test_a_new_file_is_stamped_and_reopening_keeps_the_stamp(tmp_path: Path):
    path = _path(tmp_path)
    _db(path).open_db().close()
    first = _user_version(path)
    _db(path).open_db().close()
    assert (first, _user_version(path), SCHEMA_VERSION) == (1, 1, 1)


def test_an_unstamped_file_with_the_current_tables_is_stamped_and_keeps_its_rows(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=False, repo_dirs=("/kept",))
    before = _user_version(path)
    with closing(_db(path).open_db()) as connection:
        kept = _repo_dirs(connection)
    assert (before, kept, _user_version(path)) == (0, ["/kept"], 1)


@pytest.mark.parametrize("opener", [
    pytest.param(RunsDatabase.open_db, id="open_db refuses a newer file and leaves it as it was"),
    pytest.param(RunsDatabase.open_db_for_reading, id="open_db_for_reading refuses a newer file and creates nothing"),
])
def test_a_newer_file_is_refused_and_left_as_it_was(tmp_path: Path, opener: Callable[[RunsDatabase], sqlite3.Connection]):
    path = _path(tmp_path)
    _write_newer(path)
    before = _listing(path.parent)
    with pytest.raises(StoreSchemaError) as raised:
        opener(_db(path))
    assert (raised.value.found, raised.value.path, _listing(path.parent), _tables(path)) == (
        SCHEMA_VERSION + 1,
        path,
        before,
        ["sentinel"],
    )


def test_open_db_mints_a_store_id_and_commits_it(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_db(path).open_db()) as connection:
        minted, open_transaction = RunsDatabase.store_id(connection), connection.in_transaction
    assert (bool(_HEX_ID.fullmatch(minted)), open_transaction, _store_id_rows(path)) == (True, False, [minted])


def test_the_store_id_is_stable_across_reopens(tmp_path: Path):
    path = _path(tmp_path)
    reads = [_read_store_id(_db(path).open_db) for _ in range(3)]
    assert (reads[0] is not None, len(set(reads)), _store_id_rows(path)) == (True, 1, [reads[0]])


def test_two_fresh_files_get_different_store_ids(tmp_path: Path):
    first_path, second_path = tmp_path / "one" / "runs.db", tmp_path / "two" / "runs.db"
    first, second = _read_store_id(_db(first_path).open_db), _read_store_id(_db(second_path).open_db)
    assert (first is not None, second is not None, first != second) == (True, True, True)


def test_racing_first_opens_agree_on_one_store_id(tmp_path: Path):
    path = _path(tmp_path)
    seen = _race_first_opens(_db(path), 4)
    assert (len(seen), len(set(seen)), seen[0] is not None, _store_id_rows(path)) == (4, 1, True, [seen[0]])


def test_open_db_backfills_a_store_id_into_a_stamped_file_without_one(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=True)
    before = _store_id_rows(path)
    minted = _read_store_id(_db(path).open_db)
    assert (before, bool(_HEX_ID.fullmatch(minted)), _store_id_rows(path), _user_version(path)) == (
        [],
        True,
        [minted],
        1,
    )


def test_open_db_never_changes_an_existing_store_id(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=True, existing_id="kept-as-is")
    reads = (_read_store_id(_db(path).open_db), _read_store_id(_db(path).open_db))
    assert (reads, _store_id_rows(path)) == (("kept-as-is", "kept-as-is"), ["kept-as-is"])


def test_store_id_reads_the_same_with_a_tuple_row_factory(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        with_rows = RunsDatabase.store_id(connection)
        connection.row_factory = None
        with_tuples = RunsDatabase.store_id(connection)
    assert (with_rows is not None, with_tuples) == (True, with_rows)


def test_reading_a_missing_file_gives_an_empty_projection_and_creates_nothing(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db_for_reading()) as connection:
        seen = (RunsDatabase.store_id(connection), _counts(connection))
    assert (seen, (tmp_path / "data").exists()) == ((None, dict.fromkeys(_ALL_TABLES, 0)), False)


def test_reading_a_settled_file_creates_no_sidecars(tmp_path: Path):
    path = _path(tmp_path)
    _db(path).open_db().close()
    before = _sidecars(path)
    _db(path).open_db_for_reading().close()
    assert (before, _sidecars(path)) == ([], [])


def test_a_reader_opened_before_a_writers_first_write_sees_it(tmp_path: Path):
    path = _path(tmp_path)
    _db(path).open_db().close()
    with closing(_db(path).open_db_for_reading()) as reader:
        before = _count(reader, "projects")
        with closing(_db(path).open_db()) as writer:
            _project(writer)
            writer.commit()
            after = _count(reader, "projects")
            with pytest.raises(sqlite3.OperationalError, match="readonly"):
                _project(reader)
    assert (before, after) == (0, 1)


def test_reading_a_settled_file_in_a_folder_that_cannot_be_written_creates_nothing(tmp_path: Path):
    path = _path(tmp_path)
    _db(path).open_db().close()
    with _unwritable(path.parent):
        before = _listing(path.parent)
        with closing(_db(path).open_db_for_reading()) as connection:
            read = RunsDatabase.store_id(connection)
        assert (read is not None, _listing(path.parent)) == (True, before)


def test_reading_a_settled_file_that_cannot_be_written_leaves_nothing_behind(tmp_path: Path):
    path = _path(tmp_path)
    _db(path).open_db().close()
    path.chmod(0o400)
    before = _listing(path.parent)
    with closing(_db(path).open_db_for_reading()) as connection:
        read = RunsDatabase.store_id(connection)
    assert (read is not None, _listing(path.parent)) == (True, before)


def test_reading_reads_the_store_id_open_db_minted(tmp_path: Path):
    database = _db(_path(tmp_path))
    minted = _read_store_id(database.open_db)
    assert (minted is not None, _read_store_id(database.open_db_for_reading)) == (True, minted)


def test_reading_a_current_file_never_mints_or_writes(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=True)
    before = _listing(path.parent)
    with closing(_db(path).open_db_for_reading()) as connection:
        read = RunsDatabase.store_id(connection)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            _project(connection)
    assert (read, _listing(path.parent), _store_id_rows(path)) == (None, before, [])


def test_reading_an_unstamped_file_falls_through_to_open_db(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=False, repo_dirs=("/kept",))
    with closing(_db(path).open_db_for_reading()) as connection:
        kept, read = _repo_dirs(connection), RunsDatabase.store_id(connection)
    assert (kept, read is not None, _user_version(path), _store_id_rows(path)) == (["/kept"], True, 1, [read])


def test_open_reader_is_read_only_and_sees_only_committed_rows(tmp_path: Path):
    database = _db(_path(tmp_path))
    with closing(database.open_db()) as writer, closing(database.open_reader()) as reader:
        writer.execute("INSERT INTO meta (key, value) VALUES ('committed', 'v')")
        writer.commit()
        writer.execute("INSERT INTO meta (key, value) VALUES ('uncommitted', 'v')")
        keys = _meta_keys(reader)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            reader.execute("INSERT INTO meta (key, value) VALUES ('refused', 'v')")
        writer.rollback()
    assert ("committed" in keys, "uncommitted" in keys) == (True, False)


def test_open_reader_on_a_missing_file_raises_and_creates_nothing(tmp_path: Path):
    with pytest.raises(sqlite3.OperationalError, match="unable to open database file"):
        _db(_path(tmp_path)).open_reader()
    assert not (tmp_path / "data").exists()


def test_reading_a_file_that_is_not_sqlite_raises_and_changes_nothing(tmp_path: Path):
    path = _path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_bytes(b"not a database" * 200)
    before = _listing(path.parent)
    with pytest.raises(sqlite3.DatabaseError, match="file is not a database"):
        _db(path).open_db_for_reading()
    assert _listing(path.parent) == before


def test_reading_while_a_writer_is_open_sees_its_later_commits(tmp_path: Path):
    database = _db(_path(tmp_path))
    with closing(database.open_db()) as writer, closing(database.open_db_for_reading()) as reader:
        before = _count(reader, "projects")
        _project(writer)
        writer.commit()
        after = _count(reader, "projects")
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            _project(reader)
    assert (before, after) == (0, 1)


@pytest.mark.parametrize("stamped", [True, False])
def test_opening_a_file_missing_a_column_is_refused_and_changes_nothing(tmp_path: Path, stamped: bool):
    path = _path(tmp_path)
    _write_current(path, stamped=stamped)
    _drop_column(path, "phases", "detail")
    before = (_listing(path.parent), _user_version(path))
    for open_db in (_db(path).open_db, _db(path).open_db_for_reading):
        with pytest.raises(StoreColumnsError, match=r"phases\.detail"):
            open_db()
    assert (_listing(path.parent), _user_version(path)) == before


def test_writing_into_the_empty_projection_touches_no_file(tmp_path: Path):
    database = _db(_path(tmp_path))
    with closing(database.open_db_for_reading()) as first:
        _project(first)
        first.commit()
    with closing(database.open_db_for_reading()) as second:
        count = _count(second, "projects")
    assert (count, (tmp_path / "data").exists()) == (0, False)


def test_open_reader_does_not_check_the_schema_version(tmp_path: Path):
    path = _path(tmp_path)
    _write_newer(path)
    with closing(_db(path).open_reader()) as reader:
        seen = (reader.execute("PRAGMA user_version").fetchone()[0], _count(reader, "sentinel"))
    assert seen == (SCHEMA_VERSION + 1, 0)


def _operational_error(message: str, code: int | None) -> sqlite3.OperationalError:
    error = sqlite3.OperationalError(message)
    error.sqlite_errorcode = code
    return error


def _raise_while_reading(database: RunsDatabase, error: BaseException, seen: list[sqlite3.Connection]) -> None:
    with database.reading() as connection:
        seen.append(connection)
        raise error


@pytest.mark.parametrize(
    "raised, expected",
    [
        pytest.param(_operational_error("database is locked", sqlite3.SQLITE_BUSY), StoreBusyError, id="busy"),
        pytest.param(_operational_error("database table is locked", sqlite3.SQLITE_LOCKED), StoreBusyError, id="locked"),
        pytest.param(_operational_error("disk I/O error", sqlite3.SQLITE_IOERR), StoreReadError, id="other"),
    ],
)
def test_reading_turns_an_operational_error_into_a_store_error(tmp_path: Path, raised, expected):
    with pytest.raises(expected) as caught:
        _raise_while_reading(_db(_path(tmp_path)), raised, [])
    assert (caught.value.__cause__ is raised, "disk I/O error" in str(caught.value)) == (True, expected is StoreReadError)


def test_reading_turns_an_error_while_opening_into_a_store_error(tmp_path: Path):
    class Unopenable(RunsDatabase):
        def open_db_for_reading(self) -> sqlite3.Connection:
            raise _operational_error("unable to open database file", sqlite3.SQLITE_CANTOPEN)

    with pytest.raises(StoreReadError, match="unable to open database file"):
        _raise_while_reading(Unopenable(_path(tmp_path), RandomIds()), ValueError("unreached"), [])


def test_reading_closes_its_connection_and_lets_other_errors_through(tmp_path: Path):
    seen: list[sqlite3.Connection] = []
    with pytest.raises(ValueError, match="boom"):
        _raise_while_reading(_db(_path(tmp_path)), ValueError("boom"), seen)
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        seen[0].execute("SELECT 1")


def test_immediate_holds_the_write_lock_from_begin(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_db(path).open_db()) as connection, closing(sqlite3.connect(path, timeout=0)) as blocker:
        with immediate(connection):
            during = _begin_immediate_refusal(blocker)
        after = _begin_immediate_refusal(blocker)
    assert (str(during), after) == ("database is locked", None)


def test_immediate_commits_an_open_implicit_transaction_first(tmp_path: Path):
    database = _db(_path(tmp_path))
    with closing(database.open_db()) as connection:
        _project(connection, "/first")
        opened = connection.in_transaction
        with immediate(connection):
            _project(connection, "/second")
    with closing(database.open_db()) as fresh:
        seen = sorted(_repo_dirs(fresh))
    assert (opened, seen) == (True, ["/first", "/second"])


@pytest.mark.parametrize("error", [
    pytest.param(ValueError("boom"), id="an exception is rolled back and re-raised"),
    pytest.param(KeyboardInterrupt("boom"), id="a base exception is rolled back and re-raised"),
])
def test_immediate_rolls_back_and_reraises_on_error(tmp_path: Path, error: BaseException):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        with pytest.raises(type(error), match="boom") as caught:
            _insert_then_raise(connection, error)
        seen = (_count(connection, "projects"), connection.in_transaction)
    assert (caught.value is error, seen) == (True, (0, False))


def test_immediate_rolls_back_when_the_commit_itself_fails(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
        connection.execute(
            "CREATE TABLE child (parent_id INTEGER REFERENCES parent (id) DEFERRABLE INITIALLY DEFERRED)"
        )
        connection.commit()
        with pytest.raises(sqlite3.IntegrityError):
            with immediate(connection):
                connection.execute("INSERT INTO child (parent_id) VALUES (99)")
        with immediate(connection):
            connection.execute("INSERT INTO parent (id) VALUES (1)")
        rows = connection.execute("SELECT COUNT(*) FROM child").fetchone()[0]
    assert rows == 0


def test_a_connection_refused_by_immediate_is_left_ready_for_the_next_write(tmp_path: Path):
    database = _db(_path(tmp_path))
    with closing(database.open_db()) as writer, closing(database.open_db()) as holder:
        writer.execute("PRAGMA busy_timeout = 0")
        refused = _refused_write(writer, holder)
        left_open = writer.in_transaction
        with immediate(writer):
            _project(writer, "/next")
    with closing(database.open_db()) as check:
        kept = _repo_dirs(check)
    assert (refused.sqlite_errorcode, left_open, kept) == (sqlite3.SQLITE_BUSY, False, ["/next"])


def test_read_snapshot_leaves_no_transaction_open(tmp_path: Path):
    path = _path(tmp_path)
    writer, _ = _live_writer(path)
    with closing(writer), closing(_db(path).open_db_for_reading()) as reader:
        before = reader.in_transaction
        with read_snapshot(reader) as snapshot:
            inside = (snapshot is reader, _head(reader), reader.in_transaction)
        after = reader.in_transaction
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            reader.execute("DELETE FROM projects")
    assert (before, inside, after) == (False, (True, 1, True), False)


def test_read_snapshot_hides_a_commit_made_after_its_first_read(tmp_path: Path):
    path = _path(tmp_path)
    writer, project_id = _live_writer(path)
    with closing(writer), closing(_db(path).open_db_for_reading()) as reader:
        with read_snapshot(reader):
            first, count = _head(reader), _count_events(reader)
            added = _append_event(writer, project_id)
            inside = (_head(reader), _count_events(reader))
        after = _head(reader)
    assert (added > first, inside, after) == (True, (first, count), added)


def test_read_snapshot_sees_a_commit_made_before_its_first_read(tmp_path: Path):
    path = _path(tmp_path)
    writer, project_id = _live_writer(path)
    with closing(writer), closing(_db(path).open_db_for_reading()) as reader:
        with read_snapshot(reader):
            added = _append_event(writer, project_id)
            seen = _head(reader)
    assert (added, seen) == (2, 2)


def test_without_read_snapshot_a_later_statement_sees_a_concurrent_commit(tmp_path: Path):
    path = _path(tmp_path)
    writer, project_id = _live_writer(path)
    with closing(writer), closing(_db(path).open_db_for_reading()) as reader:
        first = _head(reader)
        added = _append_event(writer, project_id)
        later = _head(reader)
    assert (added > first, later) == (True, added)


def test_read_snapshot_rolls_back_and_reraises_on_error(tmp_path: Path):
    path = _path(tmp_path)
    error = ValueError("boom")
    writer, _ = _live_writer(path)
    with closing(writer), closing(_db(path).open_db_for_reading()) as reader:
        with pytest.raises(ValueError, match="boom") as caught:
            _read_then_raise(reader, error)
        after = reader.in_transaction
    assert (caught.value is error, after) == (True, False)


def test_read_snapshot_refuses_an_open_transaction(tmp_path: Path):
    database = _db(_path(tmp_path))
    ran: list[bool] = []
    with closing(database.open_db()) as connection:
        _project(connection, "/elsewhere")
        with pytest.raises(sqlite3.OperationalError, match="within a transaction"):
            _snapshot_marking(connection, ran)
        held = (connection.in_transaction, _repo_dirs(connection))
        connection.rollback()
    with closing(database.open_db()) as check:
        after = _repo_dirs(check)
    assert (ran, held, after) == ([], (True, ["/elsewhere"]), [])


def test_read_snapshot_on_the_in_memory_projection(tmp_path: Path):
    path = _path(tmp_path)
    existed = path.exists()
    with closing(_db(path).open_db_for_reading()) as connection:
        with read_snapshot(connection):
            head = _head(connection)
        after = connection.in_transaction
    assert (existed, head, after, path.exists()) == (False, 0, False, False)


def test_read_snapshot_on_an_immutable_connection(tmp_path: Path):
    path = _path(tmp_path)
    writer, _ = _live_writer(path)
    writer.close()
    before = _sidecars(path)
    with closing(_db(path).open_db_for_reading()) as connection:
        with read_snapshot(connection):
            head = _head(connection)
        after = connection.in_transaction
    assert (before, head, after, _sidecars(path)) == ([], 1, False, [])


def test_an_sqlite_error_inside_read_snapshot_leaves_the_connection_reading(tmp_path: Path):
    path = _path(tmp_path)
    writer, _ = _live_writer(path)
    with closing(writer), closing(_db(path).open_db_for_reading()) as reader:
        with pytest.raises(sqlite3.OperationalError, match="no such table"):
            _read_a_missing_table_in_a_snapshot(reader)
        after = (reader.in_transaction, _head(reader))
    assert after == (False, 1)


def test_reading_turns_a_value_error_into_a_refusal_that_keeps_its_name(tmp_path: Path):
    raised = json.JSONDecodeError("Expecting value", "x", 0)
    with pytest.raises(RefusedValueError) as caught:
        _raise_while_reading(_db(_path(tmp_path)), raised, [])
    assert (caught.value.kind, str(caught.value), caught.value.__cause__) == ("JSONDecodeError", str(raised), raised)
