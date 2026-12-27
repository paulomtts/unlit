import re
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager, nullcontext
from datetime import UTC, datetime, timedelta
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
from unlit.modules.runstore.adapters.db_runs_reader import DbRunsReader
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_cursor import AllProjects, RunCursor
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.runs_read import RunsRead

RUN_A, RUN_B, RUN_C, RUN_D = "run-2026-10-07-01", "run-2026-10-07-02", "run-2026-10-07-03", "run-2026-10-07-04"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
EARLIER = NOW - timedelta(hours=1)
LATER = NOW + timedelta(hours=1)
DAY_BEFORE = NOW - timedelta(days=1)

LEASE = LeaseRow(run_id=RUN_A, token="t1", pid=41, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True)


class _Clock:
    """A clock that always reads `NOW`."""

    def now(self) -> datetime:
        return NOW


class _Calls:
    """A liveness predicate answering `answer`, keeping every lease row it was asked about."""

    def __init__(self, answer: bool) -> None:
        self.answer = answer
        self.asked: list[LeaseRow] = []

    def __call__(self, lease: LeaseRow) -> bool:
        self.asked.append(lease)
        return self.answer


def _alive(lease: LeaseRow) -> bool:
    return True


def _dead(lease: LeaseRow) -> bool:
    return False


def _db(root: Path) -> Path:
    return root / "data" / "runs.db"


def _client(root: Path) -> SqliteClient:
    return SqliteClient(_db(root), (Migration(SCHEMA_VERSION, SCHEMA),))


def _reader(
    root: Path,
    *,
    database: RunsDatabase | None = None,
    queries: Callable[[SqliteClient], RunQueries] = RunQueries,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
) -> DbRunsReader:
    """A reader of `root`'s database whose client is never connected; `database`, `queries` and `events` replace the
    real collaborators."""
    client = _client(root)
    return DbRunsReader(
        database=RunsDatabase(_db(root), RandomIds()) if database is None else database,
        queries=queries(client),
        events=events(client),
        leases=DbLeases(client),
        projects=DbProjects(client, LocalFiles()),
    )


def _open_store(root: Path, repo: Path, run_id: str) -> DbRunStore:
    client = _client(root)
    return DbRunStore.open(
        client, RunsDatabase(_db(root), RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), _Clock(), BusyRetry(),
        repo, run_id, NOW,
    )


def _run(repo: Path, run_id: str, *, status: str = "started", started_at: datetime = NOW) -> Run:
    return Run(
        id=run_id, workflow="milestone", repo_dir=repo, base_branch="main", branch_prefix="m1/", status=status,
        started_at=started_at, config=RunConfig(),
    )


def _record_bare(root: Path, run_id: str, repo: Path, *, started_at: datetime = NOW) -> None:
    """Record `run_id` of `repo` through the store: the run alone, no tree."""
    repo.mkdir(parents=True, exist_ok=True)
    store = _open_store(root, repo, run_id)
    try:
        store.record_run(_run(repo, run_id, started_at=started_at))
    finally:
        store.close()


def _record(root: Path, run_id: str, repo: Path, *, started_at: datetime = NOW) -> None:
    """Record `run_id` of `repo` through the store, node by node: the run, story `story-1`, subtask `card-1`, phase
    `implement` (started) and its attempt 1."""
    repo.mkdir(parents=True, exist_ok=True)
    store = _open_store(root, repo, run_id)
    try:
        store.record_run(_run(repo, run_id, started_at=started_at))
        store.record_story(StoryRun(card_id="story-1", title="The CLI", level=0, status="started"))
        store.record_subtask("story-1", SubtaskRun(card_id="card-1", branch="m1/task-card-1", base_branch="main", status="started"))
        store.record_phase("story-1", "card-1", PhaseRun(name="implement", kind="agent", status="started", started_at=started_at))
        store.record_attempt("story-1", "card-1", "implement", Attempt(n=1, dispatch=Dispatch(
            harness="claude", model="sonnet", role="coder", cwd=repo, prompt_path=repo / "prompt.txt",
            result_path=repo / "result.json",
        )))
    finally:
        store.close()


def _execute(root: Path, sql: str, params: tuple[object, ...] = ()) -> None:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute(sql, params)
        connection.commit()


def _value(root: Path, sql: str, params: tuple[object, ...] = ()) -> object:
    with closing(sqlite3.connect(_db(root))) as connection:
        return connection.execute(sql, params).fetchone()[0]


def _project_id(root: Path, repo: Path) -> int:
    return _value(root, "SELECT id FROM projects WHERE repo_dir = ?", (str(repo),))


def _head(root: Path) -> int:
    return _value(root, "SELECT MAX(seq) FROM events")


def _meta_store_id(root: Path) -> str:
    return _value(root, "SELECT value FROM meta WHERE key = 'store_id'")


def _finish(root: Path, run_id: str) -> None:
    """Mark every story, subtask and phase of `run_id` `done`, by hand."""
    for table in ("stories", "subtasks", "phases"):
        _execute(root, f"UPDATE {table} SET status = 'done' WHERE run_id = ?", (run_id,))


def _plant_lease(root: Path, run_id: str, repo: Path, *, heartbeat_at: datetime = NOW) -> None:
    _execute(
        root,
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, 't1', 41, 'h', ?, ?, 1)",
        (_project_id(root, repo), run_id, NOW.isoformat(), heartbeat_at.isoformat()),
    )


def _advance(root: Path, repo: Path) -> None:
    """Through another store: `RUN_A` becomes `done` and gains phase `review`; then a lease row of `RUN_A` lands."""
    store = _open_store(root, repo, RUN_A)
    try:
        store.record_run(_run(repo, RUN_A, status="done"))
        store.record_phase("story-1", "card-1", PhaseRun(name="review", kind="agent", status="pending"))
    finally:
        store.close()
    _plant_lease(root, RUN_A, repo)


def _tables(root: Path) -> dict[str, list[tuple]]:
    """Every row of every table, each table's rows in one stable order."""
    with closing(sqlite3.connect(_db(root))) as connection:
        names = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        return {name: sorted((tuple(row) for row in connection.execute(f"SELECT * FROM {name}")), key=repr) for name in names}


def _files(root: Path) -> list[Path]:
    """Every path under `root`, but SQLite's `-wal` and `-shm` files, which come and go with connections."""
    return sorted(path for path in root.rglob("*") if not path.name.endswith(("-wal", "-shm")))


@contextmanager
def _held_open(root: Path) -> Iterator[None]:
    """Keep one idle connection on the database, so its `-wal` and `-shm` files stay and a reader reads it live."""
    with closing(sqlite3.connect(_db(root))) as holder:
        holder.execute("SELECT COUNT(*) FROM meta").fetchone()
        yield


def _ids(read: RunsRead) -> list[str]:
    return [entry.summary.id for entry in read.entries]


class _AfterHead(DbEvents):
    """`DbEvents` whose first `head` reads the head, then runs `then` once, then returns what it read."""

    def __init__(self, store: SqliteClient, then: Callable[[], None]) -> None:
        super().__init__(store)
        self._then = then
        self._pending = True

    def head(self, *, connection: sqlite3.Connection | None = None) -> int:
        seen = super().head(connection=connection)
        if self._pending:
            self._pending = False
            self._then()
        return seen


class _AfterList(RunQueries):
    """`RunQueries` whose first `list_runs` lists, then runs `then` once, then returns what it listed."""

    def __init__(self, store: SqliteClient, then: Callable[[], None]) -> None:
        super().__init__(store)
        self._then = then
        self._pending = True

    def list_runs(
        self,
        *,
        project_id: int | None | AllProjects,
        limit: int | None = None,
        before: RunCursor | datetime | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[RunSummary]:
        listed = super().list_runs(project_id=project_id, limit=limit, before=before, connection=connection)
        if self._pending:
            self._pending = False
            self._then()
        return listed


class _ListRaises(RunQueries):
    """`RunQueries` whose `list_runs` raises."""

    def list_runs(
        self,
        *,
        project_id: int | None | AllProjects,
        limit: int | None = None,
        before: RunCursor | datetime | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[RunSummary]:
        raise RuntimeError("list_runs failed")


class _Watched(RunsDatabase):
    """`RunsDatabase` keeping every connection `open_db_for_reading` returned, and each `store_id` call's connection
    with whether a transaction was open on it."""

    def __init__(self, path: Path) -> None:
        super().__init__(path, RandomIds())
        self.opened: list[sqlite3.Connection] = []
        self.asked: list[tuple[sqlite3.Connection, bool]] = []

    def open_db_for_reading(self) -> sqlite3.Connection:
        connection = super().open_db_for_reading()
        self.opened.append(connection)
        return connection

    def store_id(self, connection: sqlite3.Connection) -> str | None:
        self.asked.append((connection, connection.in_transaction))
        return RunsDatabase.store_id(connection)


def test_a_projects_runs_newest_first_with_progress_and_project(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo, started_at=EARLIER)
    _record(tmp_path, RUN_B, repo, started_at=NOW)
    _record(tmp_path, RUN_C, repo, started_at=LATER)
    _finish(tmp_path, RUN_C)
    read = _reader(tmp_path).read(repo, None, None, _dead)
    project = RunProject(id=_project_id(tmp_path, repo), repo_dir=repo)
    assert [(entry.summary.id, entry.summary.repo_dir, entry.summary.project, entry.summary.progress) for entry in read.entries] == [
        (RUN_C, repo, project, RunProgress(stories=ProgressCount(done=1, total=1), subtasks=ProgressCount(done=1, total=1), current=None)),
        (
            RUN_B, repo, project,
            RunProgress(
                stories=ProgressCount(done=0, total=1), subtasks=ProgressCount(done=0, total=1),
                current=ProgressCurrent(card="card-1", phase="implement", attempt=1),
            ),
        ),
        (RUN_A, repo, project, RunProgress(stories=ProgressCount(done=0, total=0), subtasks=ProgressCount(done=0, total=0), current=None)),
    ]


@pytest.mark.parametrize("folder, expected", [
    pytest.param("repo", [RUN_A], id="own"),
    pytest.param("stranger", [], id="stranger-folder"),
    pytest.param(None, [RUN_D, RUN_A], id="all-projects"),
])
def test_a_folder_lists_only_its_projects_runs(tmp_path, folder, expected):
    _record_bare(tmp_path, RUN_A, tmp_path / "repo", started_at=NOW)
    _record_bare(tmp_path, RUN_D, tmp_path / "other", started_at=LATER)
    (tmp_path / "stranger").mkdir()
    assert _ids(_reader(tmp_path).read(None if folder is None else tmp_path / folder, None, None, _dead)) == expected


def _paging_runs(root: Path) -> None:
    _record_bare(root, RUN_A, root / "repo", started_at=DAY_BEFORE)
    _record_bare(root, RUN_B, root / "repo", started_at=NOW)
    _record_bare(root, RUN_C, root / "repo", started_at=NOW)
    _record_bare(root, RUN_D, root / "other", started_at=LATER)


@pytest.mark.parametrize("folder, limit, before, expected", [
    pytest.param("repo", 1, RUN_C, [RUN_B], id="by-last-run-id-through-equal-start-times"),
    pytest.param("repo", 10, None, [RUN_C, RUN_B, RUN_A], id="limit-beyond-the-listing"),
    pytest.param("repo", 10, RUN_A, [], id="the-page-after-the-last-run-is-empty"),
    pytest.param("repo", 10, "2026-10-07T12:00:00Z", [RUN_A], id="timestamp-z"),
    pytest.param("repo", 10, "2026-10-07T14:00:00+02:00", [RUN_A], id="timestamp-offset"),
    pytest.param("repo", 10, "2026-10-07T12:00:01", [RUN_C, RUN_B, RUN_A], id="timestamp-naive"),
    pytest.param("repo", 10, "2026-10-07", [RUN_A], id="timestamp-date"),
    pytest.param(None, 10, RUN_D, [RUN_C, RUN_B, RUN_A], id="another-projects-run-all-projects"),
])
def test_paging(tmp_path, folder, limit, before, expected):
    _paging_runs(tmp_path)
    assert _ids(_reader(tmp_path).read(None if folder is None else tmp_path / folder, limit, before, _dead)) == expected


def _scoped_text(run_id: str, folder: Path) -> str:
    return f"run {run_id!r} is not in the projection for {folder} (`unlit runs` lists the ones that are)"


def _cursor_text(before: str) -> str:
    return f"--before {before!r} is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)"


@pytest.mark.parametrize("folder, before, message", [
    pytest.param("repo", RUN_D, lambda root: _scoped_text(RUN_D, root / "repo"), id="another-projects-run"),
    pytest.param("stranger", RUN_A, lambda root: _scoped_text(RUN_A, root / "stranger"), id="folder-with-no-project"),
    pytest.param("repo", "yesterday", lambda root: _cursor_text("yesterday"), id="neither-id-nor-timestamp"),
    pytest.param("repo", "", lambda root: _cursor_text(""), id="empty-string"),
])
def test_a_before_that_is_no_run_of_the_scope_is_unknown(tmp_path, folder, before, message):
    _record_bare(tmp_path, RUN_A, tmp_path / "repo")
    _record_bare(tmp_path, RUN_D, tmp_path / "other", started_at=LATER)
    (tmp_path / "stranger").mkdir()
    database = _Watched(_db(tmp_path))
    with pytest.raises(UnknownRunError) as caught:
        _reader(tmp_path, database=database).read(tmp_path / folder, 5, before, _dead)
    assert str(caught.value) == message(tmp_path)
    with pytest.raises(sqlite3.ProgrammingError):
        database.opened[0].execute("SELECT 1")


@pytest.mark.parametrize("scoped", [pytest.param(True, id="scoped"), pytest.param(False, id="all-projects")])
def test_with_no_database_nothing_is_created(tmp_path, scoped):
    repo = tmp_path / "repo"
    repo.mkdir()
    before = _files(tmp_path)
    read = _reader(tmp_path).read(repo if scoped else None, None, None, _alive)
    assert (read, _files(tmp_path)) == (RunsRead(as_of_seq=0, store_id=None, entries=()), before)


def test_a_database_without_a_store_id_reads_none_and_is_not_written(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo)
    _execute(tmp_path, "DELETE FROM meta WHERE key = 'store_id'")
    before = _db(tmp_path).read_bytes()
    read = _reader(tmp_path).read(repo, None, None, _dead)
    assert (read.store_id, _ids(read), _db(tmp_path).read_bytes()) == (None, [RUN_A], before)


def test_a_newer_schema_is_refused_and_left_alone(tmp_path):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        _reader(tmp_path).read(None, None, None, _dead)
    assert _db(tmp_path).read_bytes() == before


def test_a_busy_database_is_a_store_busy_error_not_a_raw_sqlite_error(tmp_path):
    class Busy(RunsDatabase):
        def open_db_for_reading(self) -> sqlite3.Connection:
            error = sqlite3.OperationalError("database is locked")
            error.sqlite_errorcode = sqlite3.SQLITE_BUSY
            raise error

    reader = _reader(tmp_path, database=Busy(_db(tmp_path), RandomIds()))
    with pytest.raises(StoreBusyError):
        reader.read(None, None, None, _dead)


def _is_the_meta_value(root: Path) -> tuple[object, object]:
    _record_bare(root, RUN_A, root / "repo")
    return _reader(root).read(root / "repo", None, None, _dead).store_id, _meta_store_id(root)


def _stable(root: Path) -> tuple[object, object]:
    _record_bare(root, RUN_A, root / "repo")
    first, again = (_reader(root).read(None, None, None, _dead).store_id for _ in range(2))
    return (first is not None, first == again), (True, True)


def _differs_across_files(root: Path) -> tuple[object, object]:
    x, y = root / "x", root / "y"
    _record_bare(x, RUN_A, x / "repo")
    _record_bare(y, RUN_A, y / "repo")
    return _reader(x).read(None, None, None, _dead).store_id != _reader(y).read(None, None, None, _dead).store_id, True


def _on_an_empty_listing(root: Path) -> tuple[object, object]:
    _record_bare(root, RUN_D, root / "other")
    (root / "repo").mkdir()
    read = _reader(root).read(root / "repo", None, None, _dead)
    return (read.entries, read.as_of_seq, read.store_id, read.as_of_seq > 0), ((), _head(root), _meta_store_id(root), True)


@pytest.mark.parametrize("case", [
    pytest.param(_is_the_meta_value, id="is-the-meta-value"),
    pytest.param(_stable, id="stable"),
    pytest.param(_differs_across_files, id="differs-across-files"),
    pytest.param(_on_an_empty_listing, id="on-an-empty-listing"),
])
def test_store_id(tmp_path, case):
    found, expected = case(tmp_path)
    assert found == expected


def test_nothing_committed_after_the_head_is_seen(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    with _held_open(tmp_path):
        before = _reader(tmp_path).read(repo, None, None, _alive)
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, lambda: _advance(tmp_path, repo))).read(
            repo, None, None, _alive
        )
        after = _reader(tmp_path).read(repo, None, None, _alive)
    assert (during == before, during.entries[0].summary.status, during.entries[0].lease) == (True, "started", None)
    assert (after.entries[0].summary.status, after.entries[0].lease, after.as_of_seq > during.as_of_seq) == ("done", LEASE, True)


def test_every_lease_is_read_inside_the_snapshot(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    with _held_open(tmp_path):
        during = _reader(tmp_path, queries=lambda client: _AfterList(client, lambda: _advance(tmp_path, repo))).read(
            repo, None, None, _alive
        )
        after = _reader(tmp_path).read(repo, None, None, _alive)
    assert ([entry.lease for entry in during.entries], during.entries[0].summary.status) == ([None], "started")
    assert ([entry.lease for entry in after.entries], after.entries[0].live) == ([LEASE], True)


def test_the_before_cursor_is_read_inside_the_snapshot(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo, started_at=EARLIER)
    _record_bare(tmp_path, RUN_B, repo, started_at=NOW)

    def move_b_before_a() -> None:
        _execute(tmp_path, "UPDATE runs SET started_at = ? WHERE id = ?", ((EARLIER - timedelta(hours=1)).isoformat(), RUN_B))

    with _held_open(tmp_path):
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, move_b_before_a)).read(repo, 5, RUN_B, _dead)
        after = _reader(tmp_path).read(repo, 5, RUN_B, _dead)
    assert (_ids(during), _ids(after)) == ([RUN_A], [])


def test_store_id_is_read_inside_the_transaction_of_the_one_connection(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo)
    database = _Watched(_db(tmp_path))
    read = _reader(tmp_path, database=database).read(repo, 5, None, _dead)
    assert len(database.opened) == 1
    assert (database.asked, read.store_id) == ([(database.opened[0], True)], _meta_store_id(tmp_path))


def test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo, started_at=EARLIER)
    _record_bare(tmp_path, RUN_B, repo, started_at=NOW)
    _plant_lease(tmp_path, RUN_A, repo)
    predicate = _Calls(True)
    read = _reader(tmp_path).read(repo, None, None, predicate)
    assert [(entry.summary.id, entry.lease, entry.live) for entry in read.entries] == [(RUN_B, None, False), (RUN_A, LEASE, True)]
    assert predicate.asked == [LEASE]


@pytest.mark.parametrize("folder, before, queries, outcome", [
    pytest.param("repo", None, RunQueries, nullcontext(), id="listed"),
    pytest.param("stranger", None, RunQueries, nullcontext(), id="empty"),
    pytest.param("repo", "nope", RunQueries, pytest.raises(UnknownRunError), id="unknown-cursor"),
    pytest.param("repo", None, _ListRaises, pytest.raises(RuntimeError, match="list_runs failed"), id="a-reader-raises"),
])
def test_the_connection_is_closed_on_every_path(tmp_path, folder, before, queries, outcome):
    _record_bare(tmp_path, RUN_A, tmp_path / "repo")
    (tmp_path / "stranger").mkdir()
    database = _Watched(_db(tmp_path))
    with outcome:
        _reader(tmp_path, database=database, queries=queries).read(tmp_path / folder, 1, before, _dead)
    with pytest.raises(sqlite3.ProgrammingError):
        database.opened[0].execute("SELECT 1")


def test_a_writer_holding_a_write_transaction_does_not_hide_the_runs(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo)
    with closing(sqlite3.connect(_db(tmp_path))) as writer:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("UPDATE runs SET status = 'done' WHERE id = ?", (RUN_A,))
        read = _reader(tmp_path).read(repo, None, None, _dead)
        writer.rollback()
    assert [(entry.summary.id, entry.summary.status) for entry in read.entries] == [(RUN_A, "started")]


def test_reading_writes_nothing(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo, started_at=EARLIER)
    _record_bare(tmp_path, RUN_B, repo, started_at=NOW)
    _plant_lease(tmp_path, RUN_A, repo)
    tables, files = _tables(tmp_path), _files(tmp_path)
    reads = [
        _reader(tmp_path).read(project, 5, before, is_live)
        for project, before, is_live in ((repo, RUN_B, _alive), (repo, None, _dead), (None, "2026-10-08", _alive))
    ]
    assert [_ids(read) for read in reads] == [[RUN_A], [RUN_B, RUN_A], [RUN_B, RUN_A]]
    assert (_tables(tmp_path), _files(tmp_path), (tmp_path / "data" / "runs").exists()) == (tables, files, False)
