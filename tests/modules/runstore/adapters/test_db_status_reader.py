import json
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
from unlit.modules.runstore.adapters.db_status_reader import DbStatusReader
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreSchemaError
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead

RUN_A, RUN_B, RUN_C = "run-2026-10-07-01", "run-2026-10-07-02", "run-2026-10-07-03"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
EARLIER = NOW - timedelta(hours=1)
LATER = NOW + timedelta(hours=1)

LEASE = LeaseRow(run_id=RUN_A, token="t1", pid=41, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True)

FOREIGN = Mismatch(
    node={"story": None, "card": None, "phase": None, "attempt": None}, field="status", journal="started",
    projection="canceled", kind="foreign",
)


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
    leases: Callable[[SqliteClient], DbLeases] = DbLeases,
) -> DbStatusReader:
    """A reader of `root`'s database whose client is never connected; `database`, `queries`, `events` and `leases`
    replace the real collaborators."""
    client = _client(root)
    return DbStatusReader(
        database=RunsDatabase(_db(root), RandomIds()) if database is None else database,
        queries=queries(client),
        events=events(client),
        leases=leases(client),
        projects=DbProjects(client, LocalFiles()),
        replay=RunReplay(),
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


def _record(root: Path, run_id: str, repo: Path, *, started_at: datetime = NOW) -> None:
    """Record `run_id` of `repo` through the store, node by node: the run, story `story-1`, subtask `card-1`, phase
    `implement` and its attempt 1 (five events)."""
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


def _advance(root: Path, repo: Path) -> None:
    """Through another store: `RUN_A` becomes `done` and gains phase `review`; then a lease row of `RUN_A` lands."""
    store = _open_store(root, repo, RUN_A)
    try:
        store.record_run(_run(repo, RUN_A, status="done"))
        store.record_phase("story-1", "card-1", PhaseRun(name="review", kind="agent", status="pending"))
    finally:
        store.close()
    _plant_lease(root, RUN_A, repo)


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


@contextmanager
def _held_open(root: Path) -> Iterator[None]:
    """Keep one idle connection on the database, so its `-wal` and `-shm` files stay and a reader reads it live."""
    with closing(sqlite3.connect(_db(root))) as holder:
        holder.execute("SELECT COUNT(*) FROM meta").fetchone()
        yield


def _plant_lease(root: Path, run_id: str, repo: Path, *, heartbeat_at: datetime = NOW) -> None:
    _execute(
        root,
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, 't1', 41, 'h', ?, ?, 1)",
        (_project_id(root, repo), run_id, NOW.isoformat(), heartbeat_at.isoformat()),
    )


def _plant_claim(root: Path, run_id: str, repo: Path, key: str, *, token: str = "t1") -> None:
    _execute(
        root,
        "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)",
        (_project_id(root, repo), key, run_id, token, NOW.isoformat()),
    )


def _plant_control(root: Path, run_id: str, repo: Path, seq: int, *, lease: str, handled_at: datetime | None = None) -> None:
    _execute(
        root,
        "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
        " VALUES (?, ?, ?, ?, 'pause', ?, ?)",
        (_project_id(root, repo), run_id, seq, lease, NOW.isoformat(), None if handled_at is None else handled_at.isoformat()),
    )


def _plant_event(root: Path, run_id: str, repo: Path, kind: str, payload: str, *, story: str | None = None) -> int:
    """Insert one event of `run_id` with `payload` as stored text, one past the run's highest `run_seq`; return that
    `run_seq`."""
    run_seq = _value(root, "SELECT COALESCE(MAX(run_seq), 0) + 1 FROM events WHERE run_id = ?", (run_id,))
    _execute(
        root,
        "INSERT INTO events (project_id, run_id, run_seq, ts, kind, story_id, payload, source)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, 'live')",
        (_project_id(root, repo), run_id, run_seq, JournalLine.ts_text(NOW), kind, story, payload),
    )
    return run_seq


def _drop_events(root: Path, run_id: str) -> None:
    """Delete every event of `run_id`; the append-only trigger is dropped first so the rows can go."""
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute("DROP TRIGGER events_no_delete")
        connection.execute("DELETE FROM events WHERE run_id = ?", (run_id,))
        connection.commit()


def _hand_edit_run_status(root: Path, run_id: str, status: str) -> None:
    _execute(root, "UPDATE runs SET status = ? WHERE id = ?", (status, run_id))


def _drop_project(root: Path, repo: Path) -> None:
    _execute(root, "DELETE FROM projects WHERE repo_dir = ?", (str(repo),))


def _nothing(root: Path) -> None:
    return None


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


class _NoRunLines(DbEvents):
    """`DbEvents` whose `run_lines` must never be reached."""

    def run_lines(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> list[JournalLine]:
        raise AssertionError("a live lease's events were read")


class _LoadRaises(RunQueries):
    """`RunQueries` whose `load_run` raises."""

    def load_run(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> Run | None:
        raise RuntimeError("load_run failed")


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


def test_a_run_reads_as_its_dumped_tree_at_the_events_head(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    read = _reader(tmp_path).read(RUN_A, repo, _dead)
    assert (read.run_id, read.tree, read.as_of_seq, read.store_id) == (
        RUN_A, _loaded(tmp_path, RUN_A), _head(tmp_path), _meta_store_id(tmp_path)
    )
    assert read.as_of_seq > 0 and re.fullmatch(r"[0-9a-f]{32}", read.store_id) is not None


def test_the_default_run_is_the_projects_most_recent(tmp_path):
    repo, other = tmp_path / "repo", tmp_path / "other"
    _record(tmp_path, RUN_A, repo, started_at=NOW)
    _record(tmp_path, RUN_B, other, started_at=LATER)
    _record(tmp_path, RUN_C, repo, started_at=EARLIER)
    reader = _reader(tmp_path)
    assert (reader.read(None, repo, _dead).run_id, reader.read(None, other, _dead).run_id) == (RUN_A, RUN_B)


@pytest.mark.parametrize("run_id, folder, setup, expected", [
    pytest.param(RUN_A, "repo", _nothing, (RUN_A, True), id="own"),
    pytest.param(RUN_B, "repo", _nothing, (RUN_B, False), id="other-projects-run"),
    pytest.param(RUN_A, "stranger", _nothing, (RUN_A, False), id="stranger-folder"),
    pytest.param("run-nope", "repo", _nothing, ("run-nope", False), id="no-such-run"),
    pytest.param(RUN_B, None, _nothing, (RUN_B, True), id="machine-wide-finds-any"),
    pytest.param(RUN_B, None, lambda root: _drop_project(root, root / "other"), (RUN_B, True), id="machine-wide-without-a-projects-row"),
])
def test_a_project_sees_only_its_own_runs(tmp_path, run_id, folder, setup, expected):
    _record(tmp_path, RUN_A, tmp_path / "repo")
    _record(tmp_path, RUN_B, tmp_path / "other", started_at=LATER)
    (tmp_path / "stranger").mkdir()
    setup(tmp_path)
    read = _reader(tmp_path).read(run_id, None if folder is None else tmp_path / folder, _dead)
    assert (read.run_id, read.tree is not None) == expected


@pytest.mark.parametrize("run_id, scoped, expected_id", [
    pytest.param(None, True, None, id="latest"),
    pytest.param(RUN_A, True, RUN_A, id="by-id"),
    pytest.param(None, False, None, id="latest-machine-wide"),
    pytest.param(RUN_A, False, RUN_A, id="by-id-machine-wide"),
])
def test_with_no_database_nothing_is_created(tmp_path, run_id, scoped, expected_id):
    repo = tmp_path / "repo"
    repo.mkdir()
    before = _files(tmp_path)
    read = _reader(tmp_path).read(run_id, repo if scoped else None, _alive)
    assert (read, _files(tmp_path)) == (StatusRead(as_of_seq=0, store_id=None, run_id=expected_id, tree=None), before)


def test_a_database_without_a_store_id_reads_none_and_is_not_written(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    _execute(tmp_path, "DELETE FROM meta WHERE key = 'store_id'")
    before = _db(tmp_path).read_bytes()
    read = _reader(tmp_path).read(RUN_A, repo, _dead)
    assert (read.store_id, read.tree is not None, _db(tmp_path).read_bytes()) == (None, True, before)


def test_a_newer_schema_is_refused_and_left_alone(tmp_path):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        _reader(tmp_path).read(RUN_A, None, _dead)
    assert _db(tmp_path).read_bytes() == before


def test_nothing_committed_after_the_head_is_seen(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    with _held_open(tmp_path):
        before = _reader(tmp_path).read(RUN_A, repo, _dead)
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, lambda: _advance(tmp_path, repo))).read(RUN_A, repo, _dead)
        after = _reader(tmp_path).read(RUN_A, repo, _dead)
    phases = [phase["name"] for phase in after.tree["stories"][0]["subtasks"][0]["phases"]]
    assert (during == before, during.lease, during.tree["status"]) == (True, None, "started")
    assert (after.tree["status"], phases, after.lease is not None, after.as_of_seq > during.as_of_seq) == (
        "done", ["implement", "review"], True, True
    )


def test_the_default_run_is_chosen_inside_the_snapshot(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo, started_at=NOW)
    with _held_open(tmp_path):
        during = _reader(
            tmp_path, events=lambda client: _AfterHead(client, lambda: _record(tmp_path, RUN_B, repo, started_at=LATER))
        ).read(None, repo, _dead)
        after = _reader(tmp_path).read(None, repo, _dead)
    assert (during.run_id, after.run_id, after.as_of_seq > during.as_of_seq) == (RUN_A, RUN_B, True)


def test_one_connection_is_opened_and_store_id_is_read_inside_its_transaction(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    database = _Watched(_db(tmp_path))
    read = _reader(tmp_path, database=database).read(RUN_A, repo, _dead)
    assert len(database.opened) == 1
    assert (database.asked, read.store_id) == ([(database.opened[0], True)], _meta_store_id(tmp_path))


@pytest.mark.parametrize("run_id, folder, queries, outcome", [
    pytest.param(RUN_A, "repo", RunQueries, nullcontext(), id="found"),
    pytest.param(None, "empty", RunQueries, nullcontext(), id="no-latest"),
    pytest.param("run-nope", "repo", RunQueries, nullcontext(), id="unknown"),
    pytest.param(RUN_A, "repo", _LoadRaises, pytest.raises(RuntimeError, match="load_run failed"), id="a-reader-raises"),
])
def test_the_connection_is_closed_on_every_path(tmp_path, run_id, folder, queries, outcome):
    _record(tmp_path, RUN_A, tmp_path / "repo")
    (tmp_path / "empty").mkdir()
    database = _Watched(_db(tmp_path))
    with outcome:
        _reader(tmp_path, database=database, queries=queries).read(run_id, tmp_path / folder, _dead)
    with pytest.raises(sqlite3.ProgrammingError):
        database.opened[0].execute("SELECT 1")


def test_a_writer_holding_a_write_transaction_does_not_hide_the_run(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    with closing(sqlite3.connect(_db(tmp_path))) as writer:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("UPDATE runs SET status = 'done' WHERE id = ?", (RUN_A,))
        read = _reader(tmp_path).read(RUN_A, repo, _dead)
        writer.rollback()
    assert (read.run_id, read.tree["status"]) == (RUN_A, "started")


def test_store_id_is_stable_in_one_file_and_differs_across_files(tmp_path):
    x, y = tmp_path / "x", tmp_path / "y"
    _record(x, RUN_A, x / "repo")
    _record(y, RUN_A, y / "repo")
    first = _reader(x).read(RUN_A, None, _dead).store_id
    again = _reader(x).read(RUN_A, None, _dead).store_id
    other = _reader(y).read(RUN_A, None, _dead).store_id
    assert (first is not None, first == again, first != other) == (True, True, True)


def _held_lease(root: Path, repo: Path) -> None:
    _plant_lease(root, RUN_A, repo)
    _plant_claim(root, RUN_A, repo, "card:card-1")
    _plant_claim(root, RUN_A, repo, "branch:m1/task-card-1")
    _plant_claim(root, RUN_A, repo, "card:old", token="t0")


def _no_lease(root: Path, repo: Path) -> None:
    return None


@pytest.mark.parametrize("plant, answer, expected", [
    pytest.param(_no_lease, True, (None, False, (), []), id="no-lease"),
    pytest.param(_held_lease, True, (LEASE, True, ("branch:m1/task-card-1", "card:card-1"), [LEASE]), id="live"),
    pytest.param(_held_lease, False, (LEASE, False, (), [LEASE]), id="stale"),
])
def test_the_lease_requests_and_claims_are_read_as_stored(tmp_path, plant, answer, expected):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    plant(tmp_path, repo)
    _plant_control(tmp_path, RUN_A, repo, 1, lease="t1")
    _plant_control(tmp_path, RUN_A, repo, 0, lease="t0", handled_at=NOW)
    predicate = _Calls(answer)
    read = _reader(tmp_path).read(RUN_A, repo, predicate)
    assert (read.lease, read.live, read.claims, predicate.asked) == expected
    assert read.requests == (
        ControlRow(run_id=RUN_A, seq=0, lease="t0", command="pause", requested_at=NOW, handled_at=NOW),
        ControlRow(run_id=RUN_A, seq=1, lease="t1", command="pause", requested_at=NOW, handled_at=None),
    )


def _clean(root: Path, repo: Path) -> None:
    return None


def _cancelled_by_hand(root: Path, repo: Path) -> None:
    _hand_edit_run_status(root, RUN_A, "cancelled")


def _no_events(root: Path, repo: Path) -> None:
    _drop_events(root, RUN_A)


def _story_without_run(root: Path, repo: Path) -> None:
    _drop_events(root, RUN_A)
    story = {"card_id": "story-1", "title": "The CLI", "level": 0, "status": "started", "tip_branch": None}
    _plant_event(root, RUN_A, repo, "story_upsert", json.dumps(story), story="story-1")


def _other_kind(root: Path, repo: Path) -> None:
    _plant_event(root, RUN_A, repo, "from_the_future", json.dumps({"anything": "at all"}))


def _live_and_unreadable(root: Path, repo: Path) -> None:
    _cancelled_by_hand(root, repo)
    _plant_event(root, RUN_A, repo, "story_upsert", "{not json")
    _plant_lease(root, RUN_A, repo, heartbeat_at=NOW - timedelta(seconds=5))


def _stale_and_cancelled(root: Path, repo: Path) -> None:
    _cancelled_by_hand(root, repo)
    _plant_lease(root, RUN_A, repo, heartbeat_at=NOW - timedelta(seconds=31))


@pytest.mark.parametrize("plant, is_live, events, expected", [
    pytest.param(_clean, _dead, DbEvents, EventCheck("compared"), id="clean"),
    pytest.param(_cancelled_by_hand, _dead, DbEvents, EventCheck("compared", mismatches=(FOREIGN,)), id="hand-edited-cancelled"),
    pytest.param(_no_events, _dead, DbEvents, EventCheck("no_events"), id="no-events"),
    pytest.param(
        _story_without_run, _dead, DbEvents,
        EventCheck(
            "unreadable",
            error="journal line 1 is a story_upsert but no run_upsert preceded it: the head of the journal is missing",
        ),
        id="no-run-upsert",
    ),
    pytest.param(_other_kind, _dead, DbEvents, EventCheck("compared"), id="other-kind-skipped"),
    pytest.param(_live_and_unreadable, _alive, _NoRunLines, EventCheck("live"), id="live"),
    pytest.param(_stale_and_cancelled, _dead, DbEvents, EventCheck("compared", mismatches=(FOREIGN,)), id="stale"),
])
def test_the_events_are_checked_unless_the_lease_is_live(tmp_path, plant, is_live, events, expected):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    plant(tmp_path, repo)
    assert _reader(tmp_path, events=events).read(RUN_A, repo, is_live).events == expected


@pytest.mark.parametrize("kind, payload, needles", [
    pytest.param("story_upsert", "{not json", ("run_seq {run_seq}", "not JSON"), id="payload-not-json"),
    pytest.param("run_upsert", json.dumps({"id": RUN_A, "status": "not-a-status"}), ("validation error",), id="validation-error"),
])
def test_unreadable_events_say_why(tmp_path, kind, payload, needles):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    run_seq = _plant_event(tmp_path, RUN_A, repo, kind, payload)
    check = _reader(tmp_path).read(RUN_A, repo, _dead).events
    missing = [needle.format(run_seq=run_seq) for needle in needles if needle.format(run_seq=run_seq) not in check.error]
    assert (check.state, check.mismatches, missing) == ("unreadable", (), [])


def test_reading_writes_nothing(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    _cancelled_by_hand(tmp_path, repo)
    _plant_lease(tmp_path, RUN_A, repo)
    _plant_claim(tmp_path, RUN_A, repo, "card:card-1")
    _plant_control(tmp_path, RUN_A, repo, 0, lease="t1")
    tables, files = _tables(tmp_path), _files(tmp_path)
    live, stale = (_reader(tmp_path).read(RUN_A, repo, is_live) for is_live in (_alive, _dead))
    assert (live.claims, stale.events) == (("card:card-1",), EventCheck("compared", mismatches=(FOREIGN,)))
    assert (_tables(tmp_path), _files(tmp_path), (tmp_path / "data" / "runs").exists()) == (tables, files, False)


def test_a_projection_the_records_refuse_raises_and_closes(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    _hand_edit_run_status(tmp_path, RUN_A, "bogus")
    database = _Watched(_db(tmp_path))
    with pytest.raises(ValueError, match="validation error"):
        _reader(tmp_path, database=database).read(RUN_A, repo, _dead)
    with pytest.raises(sqlite3.ProgrammingError):
        database.opened[0].execute("SELECT 1")
