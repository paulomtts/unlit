import sqlite3
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest

from unlit.infra.ids import RandomIds
from unlit.infra.sql.opening import enable_wal
from unlit.modules.runstore.adapters.runs_database import BUSY_TIMEOUT_SECONDS, RunsDatabase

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


def _in_worker(job: Callable[[], object]) -> object:
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(job).result()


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
    assert indexes == [("events_project_seq", "events"), ("events_run_seq", "events")]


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
