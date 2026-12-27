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
from unlit.modules.runstore.adapters.db_logs_reader import DbLogsReader
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreSchemaError
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun

RUN_A, RUN_B = "run-2026-10-07-01", "run-2026-10-07-02"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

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
    projects: Callable[[SqliteClient], DbProjects] = _projects_of,
) -> DbLogsReader:
    """A reader of `root`'s database whose client is never connected; the keywords replace the real collaborators."""
    client = _client(root)
    return DbLogsReader(
        database=RunsDatabase(_db(root), RandomIds()) if database is None else database,
        queries=queries(client),
        projects=projects(client),
    )


def _open_store(root: Path, repo: Path, run_id: str) -> DbRunStore:
    client = _client(root)
    return DbRunStore.open(
        client, RunsDatabase(_db(root), RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), _Clock(), BusyRetry(),
        repo, run_id, NOW,
    )


def _record(root: Path, run_id: str, repo: Path) -> None:
    """Record `run_id` of `repo` through the store: the run, story `story-1`, subtask `card-1`, phase `implement` and
    its attempt 1 with its three artifact paths."""
    repo.mkdir(parents=True, exist_ok=True)
    store = _open_store(root, repo, run_id)
    try:
        store.record_run(Run(
            id=run_id, workflow="milestone", repo_dir=repo, base_branch="main", branch_prefix="m1/", status="started",
            started_at=NOW, config=RunConfig(),
        ))
        store.record_story(StoryRun(card_id="story-1", title="The CLI", level=0, status="started"))
        store.record_subtask("story-1", SubtaskRun(card_id="card-1", branch="m1/task-card-1", base_branch="main", status="started"))
        store.record_phase("story-1", "card-1", PhaseRun(name="implement", kind="agent", status="started", started_at=NOW))
        store.record_attempt("story-1", "card-1", "implement", Attempt(
            n=1,
            dispatch=Dispatch(
                harness="claude", model="sonnet", role="coder", cwd=repo, prompt_path=repo / "prompt.txt",
                result_path=repo / "result.json",
            ),
            prompt_path=repo / "prompt.txt", result_path=repo / "result.json", stdout_path=repo / "stdout.log",
        ))
    finally:
        store.close()


def _execute(root: Path, sql: str, params: tuple[object, ...] = ()) -> None:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute(sql, params)
        connection.commit()


def _project_id(root: Path, repo: Path) -> int:
    with closing(sqlite3.connect(_db(root))) as connection:
        return connection.execute("SELECT id FROM projects WHERE repo_dir = ?", (str(repo),)).fetchone()[0]


def _plant_lease_and_claim(root: Path, run_id: str, repo: Path) -> None:
    _execute(
        root,
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, 't1', 41, 'h', ?, ?, 1)",
        (_project_id(root, repo), run_id, NOW.isoformat(), NOW.isoformat()),
    )
    _execute(
        root,
        "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, 't1', ?)",
        (_project_id(root, repo), "card:card-1", run_id, NOW.isoformat()),
    )


def _loaded(root: Path, run_id: str) -> dict[str, object]:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.row_factory = sqlite3.Row
        run = RunQueries(_client(root)).load_run(run_id, connection=connection)
    assert run is not None
    return run.model_dump()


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


def _note(notes: Notes, name: str, connection: sqlite3.Connection | None) -> None:
    notes.append((name, connection, connection is not None and connection.in_transaction))


class _NotedQueries(RunQueries):
    """`RunQueries` noting, for `load_run` and `run_project_id`, its name, its connection and whether a transaction was
    open on it."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store)
        self.notes = notes

    def load_run(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> Run | None:
        _note(self.notes, "load_run", connection)
        return super().load_run(run_id, connection=connection)

    def run_project_id(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> int | None:
        _note(self.notes, "run_project_id", connection)
        return super().run_project_id(run_id, connection=connection)


class _NotedProjects(DbProjects):
    """`DbProjects` noting each `lookup` as `_NotedQueries` notes its reads."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store, LocalFiles())
        self.notes = notes

    def lookup(self, repo_dir: Path, *, connection: sqlite3.Connection | None = None) -> int | None:
        _note(self.notes, "lookup", connection)
        return super().lookup(repo_dir, connection=connection)


class _LoadRaises(RunQueries):
    """`RunQueries` whose `load_run` raises."""

    def load_run(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> Run | None:
        raise RuntimeError("load_run failed")


class _Watched(RunsDatabase):
    """`RunsDatabase` keeping every connection `open_db_for_reading` returned."""

    def __init__(self, path: Path) -> None:
        super().__init__(path, RandomIds())
        self.opened: list[sqlite3.Connection] = []

    def open_db_for_reading(self) -> sqlite3.Connection:
        connection = super().open_db_for_reading()
        self.opened.append(connection)
        return connection


def test_a_run_of_this_project_reads_as_its_dumped_tree(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    tree = _reader(tmp_path).run_tree(RUN_A, repo)
    assert tree == _loaded(tmp_path, RUN_A)
    assert tree["stories"][0]["subtasks"][0]["phases"][0]["attempts"][0]["stdout_path"] == repo / "stdout.log"


@pytest.mark.parametrize("run_id, folder", [
    pytest.param("run-nope", "repo", id="unknown-run"),
    pytest.param(RUN_B, "repo", id="another-projects-run"),
    pytest.param(RUN_A, "stranger", id="unrecorded-root"),
])
def test_other_runs_read_as_none(tmp_path, run_id, folder):
    _record(tmp_path, RUN_A, tmp_path / "repo")
    _record(tmp_path, RUN_B, tmp_path / "other")
    (tmp_path / "stranger").mkdir()
    assert _reader(tmp_path).run_tree(run_id, tmp_path / folder) is None


def test_with_no_database_nothing_is_created(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    before = _files(tmp_path)
    assert (_reader(tmp_path).run_tree(RUN_A, repo), _files(tmp_path)) == (None, before)


def test_a_newer_schema_is_refused_and_left_alone(tmp_path):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        _reader(tmp_path).run_tree(RUN_A, tmp_path)
    assert _db(tmp_path).read_bytes() == before


@pytest.mark.parametrize("run_id, expected", [
    pytest.param(RUN_A, ["load_run", "run_project_id", "lookup"], id="found"),
    pytest.param("run-nope", ["load_run"], id="unknown"),
])
def test_one_connection_one_snapshot(tmp_path, run_id, expected):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    notes: Notes = []
    database = _Watched(_db(tmp_path))
    reader = _reader(
        tmp_path,
        database=database,
        queries=lambda client: _NotedQueries(client, notes),
        projects=lambda client: _NotedProjects(client, notes),
    )
    reader.run_tree(run_id, repo)
    assert len(database.opened) == 1
    assert notes == [(name, database.opened[0], True) for name in expected]


@pytest.mark.parametrize("run_id, queries, outcome", [
    pytest.param(RUN_A, RunQueries, nullcontext(), id="found"),
    pytest.param("run-nope", RunQueries, nullcontext(), id="none"),
    pytest.param(RUN_A, _LoadRaises, pytest.raises(RuntimeError, match="load_run failed"), id="a-query-raises"),
])
def test_the_connection_is_closed_on_every_path(tmp_path, run_id, queries, outcome):
    _record(tmp_path, RUN_A, tmp_path / "repo")
    database = _Watched(_db(tmp_path))
    with outcome:
        _reader(tmp_path, database=database, queries=queries).run_tree(run_id, tmp_path / "repo")
    assert (len(database.opened), _closed(database.opened[0])) == (1, True)


def test_reading_writes_nothing(tmp_path):
    repo, other, stranger = tmp_path / "repo", tmp_path / "other", tmp_path / "stranger"
    _record(tmp_path, RUN_A, repo)
    _record(tmp_path, RUN_B, other)
    _plant_lease_and_claim(tmp_path, RUN_A, repo)
    stranger.mkdir()
    tables, files = _tables(tmp_path), _files(tmp_path)
    reader = _reader(tmp_path)
    trees = [
        reader.run_tree(RUN_A, repo), reader.run_tree(RUN_B, repo), reader.run_tree("run-nope", repo),
        reader.run_tree(RUN_A, stranger),
    ]
    assert [tree is not None for tree in trees] == [True, False, False, False]
    assert (_tables(tmp_path), _files(tmp_path), (tmp_path / "data" / "runs").exists()) == (tables, files, False)
