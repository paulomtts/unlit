import re
import sqlite3
from collections.abc import Callable
from contextlib import closing, nullcontext
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.db_watch_reader import DbWatchReader
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreSchemaError, UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import JOURNAL_NAME
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart

RUN_A, RUN_B, RUN_C = "run-2026-10-07-01", "run-2026-10-07-02", "run-2026-10-07-03"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TS = "2026-10-07T12:00:00Z"

Planted = tuple[str, str, str, dict[str, object]]

Notes = list[tuple[str, sqlite3.Connection | None, bool]]


class _Clock:
    """A clock that always reads `NOW`."""

    def now(self) -> datetime:
        return NOW


def _db(root: Path) -> Path:
    return root / "data" / "runs.db"


def _client(root: Path) -> SqliteClient:
    return SqliteClient(_db(root), (Migration(SCHEMA_VERSION, SCHEMA),))


def _projects_of(client: SqliteClient) -> DbProjects:
    return DbProjects(client, LocalFiles())


def _reader(
    root: Path,
    *,
    database: RunsDatabase | None = None,
    queries: Callable[[SqliteClient], RunQueries] = RunQueries,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
    projects: Callable[[SqliteClient], DbProjects] = _projects_of,
) -> DbWatchReader:
    """A reader of `root`'s database whose client is never connected; the keywords replace the real collaborators."""
    client = _client(root)
    return DbWatchReader(
        database=RunsDatabase(_db(root), RandomIds()) if database is None else database,
        queries=queries(client),
        events=events(client),
        projects=projects(client),
    )


def _plant(root: Path, planted: list[Planted]) -> list[EventRow]:
    """Register the projects of folders `root / "repo"` and `root / "other"` (both created), then insert one event per
    `(run, folder name, kind, payload)`, in the order given, committed; the rows as stored."""
    client = _client(root)
    projects, events = _projects_of(client), DbEvents(client)
    with client.connect() as connection:
        ids = {}
        for name in ("repo", "other"):
            (root / name).mkdir(exist_ok=True)
            ids[name] = projects.register(root / name, NOW)
        rows = [
            events.insert(project_id=ids[folder], run_id=run, ts=TS, kind=kind, payload=payload, source="live")
            for run, folder, kind, payload in planted
        ]
        connection.commit()
    client.close()
    return rows


def _interleaved(root: Path) -> tuple[list[EventRow], list[EventRow]]:
    """Five `RUN_A` events in `repo`, each followed by a `RUN_B` event in `other`: `RUN_A`'s rows hold the odd `seq`s 1
    to 9, `RUN_B`'s the even ones, and the head, 10, is `RUN_B`'s."""
    planted: list[Planted] = []
    for n in range(5):
        planted += [(RUN_A, "repo", "phase_upsert", {"n": n}), (RUN_B, "other", "run_upsert", {"n": n})]
    rows = _plant(root, planted)
    return rows[0::2], rows[1::2]


def _in_seq_order(a_rows: list[EventRow], b_rows: list[EventRow]) -> tuple[EventRow, ...]:
    return tuple(sorted(a_rows + b_rows, key=lambda row: row.seq))


def _execute(root: Path, sql: str, params: tuple[object, ...] = ()) -> None:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute(sql, params)
        connection.commit()


def _runs_row(root: Path, run_id: str) -> None:
    """A `runs` row of `run_id` in the first project, with no event."""
    _execute(
        root,
        "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at, config)"
        " VALUES ((SELECT MIN(id) FROM projects), ?, 'milestone', '/runs-repo', 'main', 'm1/', 'started', ?, '{}')",
        (run_id, NOW.isoformat()),
    )


def _plant_lease(root: Path, project_id: int) -> None:
    _execute(
        root,
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, 't1', 41, 'h', ?, ?, 1)",
        (project_id, RUN_A, NOW.isoformat(), NOW.isoformat()),
    )


def _plant_undecodable(root: Path, project_id: int) -> None:
    """A committed `RUN_A` row whose payload is not JSON."""
    _execute(
        root,
        "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
        " VALUES (?, ?, 99, ?, 'phase_upsert', 'not json', 'live')",
        (project_id, RUN_A, TS),
    )


def _known_by_runs_row(root: Path) -> None:
    _plant(root, [])
    _runs_row(root, RUN_C)


def _known_by_lease_events(root: Path) -> None:
    _plant(root, [(RUN_C, "repo", "lease_acquired", {"token": "t1"}), (RUN_C, "repo", "lease_taken_over", {"token": "t2"})])


def _escape_journal(root: Path) -> None:
    """`_interleaved`, and a journal one level above the runs folder, which a path-like id would reach if it were ever
    joined onto a path."""
    _interleaved(root)
    folder = root / "data" / "escape"
    folder.mkdir()
    (folder / JOURNAL_NAME).write_text("not json\n", encoding="utf-8")


def _tables(root: Path) -> dict[str, list[tuple]]:
    """Every row of every table, each table's rows in one stable order."""
    with closing(sqlite3.connect(_db(root))) as connection:
        names = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        return {name: sorted((tuple(row) for row in connection.execute(f"SELECT * FROM {name}")), key=repr) for name in names}


def _files(root: Path) -> list[Path]:
    """Every path under `root`, but SQLite's `-wal` and `-shm` files, which come and go with connections."""
    return sorted(path for path in root.rglob("*") if not path.name.endswith(("-wal", "-shm")))


def _closed(connection: sqlite3.Connection) -> bool:
    try:
        connection.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def _unknown(run_id: str) -> str:
    return f"run {run_id!r} is not in the projection (`unlit runs --all-projects` lists the ones that are)"


def _meta_store_id(root: Path) -> str:
    with closing(sqlite3.connect(_db(root))) as connection:
        return connection.execute("SELECT value FROM meta WHERE key = 'store_id'").fetchone()[0]


def _stamped(root: Path) -> list[EventRow]:
    """A database stamped by `open_db` (so it has a store id), then one event in each project."""
    RunsDatabase(_db(root), RandomIds()).open_db().close()
    return _plant(root, [(RUN_A, "repo", "run_upsert", {}), (RUN_B, "other", "run_upsert", {})])


def _no_database(root: Path) -> list[EventRow]:
    return []


def _open_store(root: Path, repo: Path, run_id: str) -> DbRunStore:
    client = _client(root)
    return DbRunStore.open(
        client, RunsDatabase(_db(root), RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), _Clock(), BusyRetry(),
        repo, run_id, NOW,
    )


class _ReadRaises(DbEvents):
    """`DbEvents` whose forward read raises."""

    def read(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        raise RuntimeError("read failed")


def _note(notes: Notes, name: str, connection: sqlite3.Connection | None) -> None:
    notes.append((name, connection, connection is not None and connection.in_transaction))


class _NotedEvents(DbEvents):
    """`DbEvents` noting, for each read, its name, the connection it was given and whether a transaction was open on it."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store)
        self.notes = notes

    def head(self, *, connection: sqlite3.Connection | None = None) -> int:
        _note(self.notes, "head", connection)
        return super().head(connection=connection)

    def read(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        _note(self.notes, "read", connection)
        return super().read(after_seq=after_seq, limit=limit, run_id=run_id, project_id=project_id, connection=connection)


class _NotedQueries(RunQueries):
    """`RunQueries` noting each `run_known` as `_NotedEvents` notes its reads."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store)
        self.notes = notes

    def run_known(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> bool:
        _note(self.notes, "run_known", connection)
        return super().run_known(run_id, connection=connection)


class _NotedProjects(DbProjects):
    """`DbProjects` noting each `lookup` as `_NotedEvents` notes its reads."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store, LocalFiles())
        self.notes = notes

    def lookup(self, repo_dir: Path, *, connection: sqlite3.Connection | None = None) -> int | None:
        _note(self.notes, "lookup", connection)
        return super().lookup(repo_dir, connection=connection)


class _Watched(RunsDatabase):
    """`RunsDatabase` keeping every connection `open_db_for_reading` returned, and noting each `store_id` call as
    `_NotedEvents` notes its reads."""

    def __init__(self, path: Path, notes: Notes) -> None:
        super().__init__(path, RandomIds())
        self.opened: list[sqlite3.Connection] = []
        self.notes = notes

    def open_db_for_reading(self) -> sqlite3.Connection:
        connection = super().open_db_for_reading()
        self.opened.append(connection)
        return connection

    def store_id(self, connection: sqlite3.Connection) -> str | None:
        _note(self.notes, "store_id", connection)
        return RunsDatabase.store_id(connection)


def _noted(root: Path, notes: Notes) -> tuple[DbWatchReader, _Watched]:
    """A reader whose every collaborator notes its reads into `notes`, and its watched database."""
    database = _Watched(_db(root), notes)
    reader = _reader(
        root,
        database=database,
        queries=lambda client: _NotedQueries(client, notes),
        events=lambda client: _NotedEvents(client, notes),
        projects=lambda client: _NotedProjects(client, notes),
    )
    return reader, database


@pytest.mark.parametrize("seed, run_id, outcome", [
    pytest.param(_interleaved, RUN_A, nullcontext(), id="known-by-events"),
    pytest.param(_known_by_runs_row, RUN_C, nullcontext(), id="known-by-runs-row-only"),
    pytest.param(_known_by_lease_events, RUN_C, nullcontext(), id="known-by-lease-events"),
    pytest.param(_interleaved, RUN_C, pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_C))), id="unknown"),
    pytest.param(_escape_journal, "../escape", pytest.raises(UnknownRunError, match=re.escape(_unknown("../escape"))), id="dotdot-escape"),
    pytest.param(_escape_journal, "a/b", pytest.raises(UnknownRunError, match=re.escape(_unknown("a/b"))), id="slash"),
    pytest.param(_escape_journal, ".", pytest.raises(UnknownRunError, match=re.escape(_unknown("."))), id="dot"),
    pytest.param(_escape_journal, "..", pytest.raises(UnknownRunError, match=re.escape(_unknown(".."))), id="dotdot"),
    pytest.param(_escape_journal, "", pytest.raises(UnknownRunError, match=re.escape(_unknown(""))), id="empty"),
])
def test_check_run(tmp_path, seed, run_id, outcome):
    seed(tmp_path)
    before = _files(tmp_path)
    with outcome:
        _reader(tmp_path).check_run(run_id)
    assert _files(tmp_path) == before


@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda reader, root: reader.read(RUN_A, None, 0), lambda a, b: tuple(a), id="one-run"),
    pytest.param(lambda reader, root: reader.read(None, None, 0), _in_seq_order, id="every-project-in-gseq-order"),
    pytest.param(lambda reader, root: reader.read(None, root / "other", 0), lambda a, b: tuple(b), id="one-project"),
    pytest.param(
        lambda reader, root: reader.read(None, root / "repo" / ".." / "other", 0), lambda a, b: tuple(b),
        id="one-project-dotdot-spelling",
    ),
    pytest.param(lambda reader, root: reader.read(None, root / "never", 0), lambda a, b: (), id="project-unknown"),
    pytest.param(lambda reader, root: reader.read(None, root / "missing", 0), lambda a, b: (), id="project-missing"),
    pytest.param(lambda reader, root: reader.read(RUN_A, None, 5), lambda a, b: tuple(a[3:]), id="after-seq"),
    pytest.param(lambda reader, root: reader.read(None, None, 10), lambda a, b: (), id="after-seq-at-head"),
    pytest.param(lambda reader, root: reader.read(None, None, 999), lambda a, b: (), id="after-seq-above-head"),
])
def test_read(tmp_path, read, expected):
    a_rows, b_rows = _interleaved(tmp_path)
    (tmp_path / "never").mkdir()
    assert read(_reader(tmp_path), tmp_path) == expected(a_rows, b_rows)


def test_read_of_an_unknown_run_is_refused(tmp_path):
    _interleaved(tmp_path)
    with pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_C))):
        _reader(tmp_path).read(RUN_C, None, 0)


def test_a_run_with_no_journal_file_is_served_from_the_database(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    store = _open_store(tmp_path, repo, RUN_A)
    try:
        store.record_run(Run(
            id=RUN_A, workflow="milestone", repo_dir=repo, base_branch="main", branch_prefix="m1/", status="started",
            started_at=NOW, config=RunConfig(),
        ))
        store.record_story(StoryRun(card_id="story-1", title="The CLI", level=0, status="started"))
        store.record_subtask("story-1", SubtaskRun(card_id="card-1", branch="m1/task-card-1", base_branch="main", status="started"))
    finally:
        store.close()
    journals_before = sorted(tmp_path.rglob(JOURNAL_NAME))
    rows = _reader(tmp_path).read(RUN_A, None, 0)
    assert [(row.run_seq, row.kind) for row in rows] == [(1, "run_upsert"), (2, "story_upsert"), (3, "subtask_upsert")]
    assert (journals_before, sorted(tmp_path.rglob(JOURNAL_NAME))) == ([], [])


@pytest.mark.parametrize("seed, expected", [
    pytest.param(_stamped, lambda root, rows: WatchStart(rows[-1].seq, _meta_store_id(root)), id="recorded"),
    pytest.param(_no_database, lambda root, rows: WatchStart(0, None), id="no-database"),
])
def test_start_reads_head_and_store_id(tmp_path, seed, expected):
    rows = seed(tmp_path)
    before = _files(tmp_path)
    assert (_reader(tmp_path).start(), _files(tmp_path)) == (expected(tmp_path, rows), before)


@pytest.mark.parametrize("poll, expected, asked", [
    pytest.param(
        lambda reader, root, a: reader.poll(a[1].seq, RUN_A, None, None), lambda a, b: WatchPoll(None, tuple(a[2:])), ["read"],
        id="above-cursor",
    ),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, root / "never", None), lambda a, b: WatchPoll(None, ()), ["lookup"],
        id="project-not-yet-recorded",
    ),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, root / "other", None), lambda a, b: WatchPoll(b[0].project_id, tuple(b)),
        ["lookup", "read"], id="project-found",
    ),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, root / "never", a[0].project_id),
        lambda a, b: WatchPoll(a[0].project_id, tuple(a)), ["read"], id="project-id-kept",
    ),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, None, None), lambda a, b: WatchPoll(None, _in_seq_order(a, b)), ["read"],
        id="every-project",
    ),
])
def test_poll(tmp_path, poll, expected, asked):
    a_rows, b_rows = _interleaved(tmp_path)
    (tmp_path / "never").mkdir()
    notes: Notes = []
    reader, _ = _noted(tmp_path, notes)
    found = poll(reader, tmp_path, a_rows)
    assert (found, [name for name, _, _ in notes]) == (expected(a_rows, b_rows), asked)


def test_poll_reads_a_database_created_later(tmp_path):
    reader = _reader(tmp_path)
    first = reader.poll(0, None, None, None)
    absent = not _db(tmp_path).exists()
    rows = _plant(tmp_path, [(RUN_A, "repo", "run_upsert", {})])
    assert (first, absent, reader.poll(0, None, None, None)) == (WatchPoll(None, ()), True, WatchPoll(None, tuple(rows)))


@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda reader: reader.read(None, None, 0), lambda rows: tuple(rows), id="read"),
    pytest.param(lambda reader: reader.poll(0, None, None, None), lambda rows: WatchPoll(None, tuple(rows)), id="poll"),
])
def test_reads_past_a_writer_holding_a_write_transaction(tmp_path, read, expected):
    rows = _plant(tmp_path, [(RUN_A, "repo", "run_upsert", {"n": 0})])
    with closing(sqlite3.connect(_db(tmp_path), isolation_level=None)) as writer:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
            " VALUES (?, ?, 2, ?, 'story_upsert', '{}', 'live')",
            (rows[0].project_id, RUN_A, TS),
        )
        found = read(_reader(tmp_path))
        writer.execute("ROLLBACK")
    assert found == expected(rows)


@pytest.mark.parametrize("read, outcome, expected", [
    pytest.param(
        lambda reader, root: reader.check_run(RUN_A), pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_A))), None,
        id="check-run",
    ),
    pytest.param(
        lambda reader, root: reader.read(RUN_A, None, 0), pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_A))), None,
        id="read-run",
    ),
    pytest.param(lambda reader, root: reader.read(None, None, 0), nullcontext(), (), id="read-all"),
    pytest.param(lambda reader, root: reader.read(None, root / "repo", 3), nullcontext(), (), id="read-project"),
    pytest.param(lambda reader, root: reader.start(), nullcontext(), WatchStart(0, None), id="start"),
    pytest.param(lambda reader, root: reader.poll(0, None, None, None), nullcontext(), WatchPoll(None, ()), id="poll-all"),
    pytest.param(
        lambda reader, root: reader.poll(2, None, root / "repo", None), nullcontext(), WatchPoll(None, ()), id="poll-project",
    ),
])
def test_with_no_database_nothing_is_created(tmp_path, read, outcome, expected):
    (tmp_path / "repo").mkdir()
    before = _files(tmp_path)
    found = None
    with outcome:
        found = read(_reader(tmp_path), tmp_path)
    assert (found, _files(tmp_path)) == (expected, before)


@pytest.mark.parametrize("read", [
    pytest.param(lambda reader: reader.check_run(RUN_A), id="check-run"),
    pytest.param(lambda reader: reader.read(None, None, 0), id="read"),
    pytest.param(lambda reader: reader.start(), id="start"),
    pytest.param(lambda reader: reader.poll(0, None, None, None), id="poll"),
])
def test_a_newer_schema_is_refused_and_left_alone(tmp_path, read):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        read(_reader(tmp_path))
    assert _db(tmp_path).read_bytes() == before


@pytest.mark.parametrize("call, expected", [
    pytest.param(lambda reader, root, a: reader.check_run(RUN_A), ["run_known"], id="check-run"),
    pytest.param(lambda reader, root, a: reader.read(RUN_A, None, 0), ["run_known", "read"], id="read-run"),
    pytest.param(lambda reader, root, a: reader.read(None, None, 0), ["read"], id="read-all"),
    pytest.param(lambda reader, root, a: reader.read(None, root / "other", 0), ["lookup", "read"], id="read-project"),
    pytest.param(lambda reader, root, a: reader.read(None, root / "never", 0), ["lookup"], id="read-project-unrecorded"),
    pytest.param(lambda reader, root, a: reader.start(), ["head", "store_id"], id="start"),
    pytest.param(lambda reader, root, a: reader.poll(0, None, None, None), ["read"], id="poll-all"),
    pytest.param(lambda reader, root, a: reader.poll(0, None, root / "never", None), ["lookup"], id="poll-project-unrecorded"),
    pytest.param(lambda reader, root, a: reader.poll(0, None, root / "other", None), ["lookup", "read"], id="poll-project-found"),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, root / "never", a[0].project_id), ["read"], id="poll-project-id-kept",
    ),
])
def test_each_call_one_connection_one_snapshot(tmp_path, call, expected):
    a_rows, _ = _interleaved(tmp_path)
    (tmp_path / "never").mkdir()
    notes: Notes = []
    reader, database = _noted(tmp_path, notes)
    call(reader, tmp_path, a_rows)
    assert len(database.opened) == 1
    assert notes == [(name, database.opened[0], True) for name in expected]


@pytest.mark.parametrize("call, events, outcome", [
    pytest.param(lambda reader, root: reader.read(RUN_A, None, 0), DbEvents, nullcontext(), id="found"),
    pytest.param(lambda reader, root: reader.read(None, root / "never", 0), DbEvents, nullcontext(), id="none"),
    pytest.param(lambda reader, root: reader.check_run(RUN_C), DbEvents, pytest.raises(UnknownRunError), id="unknown-run"),
    pytest.param(
        lambda reader, root: reader.read(RUN_A, None, 0), _ReadRaises, pytest.raises(RuntimeError, match="read failed"),
        id="a-query-raises",
    ),
    pytest.param(lambda reader, root: reader.start(), DbEvents, nullcontext(), id="start"),
    pytest.param(lambda reader, root: reader.poll(0, RUN_A, None, None), DbEvents, nullcontext(), id="poll-found"),
    pytest.param(
        lambda reader, root: reader.poll(0, None, None, None), _ReadRaises, pytest.raises(RuntimeError, match="read failed"),
        id="poll-a-query-raises",
    ),
])
def test_the_connection_is_closed_on_every_path(tmp_path, call, events, outcome):
    _interleaved(tmp_path)
    (tmp_path / "never").mkdir()
    database = _Watched(_db(tmp_path), [])
    with outcome:
        call(_reader(tmp_path, database=database, events=events), tmp_path)
    assert (len(database.opened), _closed(database.opened[0])) == (1, True)


def test_reading_writes_nothing(tmp_path):
    a_rows, _ = _interleaved(tmp_path)
    _runs_row(tmp_path, RUN_C)
    _plant_lease(tmp_path, a_rows[0].project_id)
    tables, files = _tables(tmp_path), _files(tmp_path)
    reader = _reader(tmp_path)
    checked = [reader.check_run(RUN_A), reader.check_run(RUN_C)]
    reads = [
        reader.read(RUN_A, None, 0),
        reader.read(None, None, a_rows[2].seq),
        reader.read(None, tmp_path / "other", 0),
        reader.read(RUN_C, None, 0),
    ]
    polls = [
        reader.poll(0, None, None, None),
        reader.poll(a_rows[2].seq, RUN_A, None, None),
        reader.poll(0, None, tmp_path / "other", None),
        reader.poll(0, None, tmp_path / "never-recorded", None),
    ]
    assert (checked, [len(read) for read in reads], [len(poll.rows) for poll in polls]) == ([None, None], [5, 5, 5, 0], [10, 2, 5, 0])
    assert reader.start().head == a_rows[-1].seq + 1
    assert (_tables(tmp_path), _files(tmp_path)) == (tables, files)


@pytest.mark.parametrize("read", [
    pytest.param(lambda reader: reader.read(RUN_A, None, 0), id="read"),
    pytest.param(lambda reader: reader.poll(0, None, None, None), id="poll"),
])
def test_an_undecodable_row_raises(tmp_path, read):
    a_rows, _ = _interleaved(tmp_path)
    _plant_undecodable(tmp_path, a_rows[0].project_id)
    with pytest.raises(ValueError, match="Expecting value"):
        read(_reader(tmp_path))
