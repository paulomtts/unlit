import re
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager, nullcontext
from datetime import UTC, datetime
from pathlib import Path
from typing import get_args

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_events_reader import DbEventsReader
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreSchemaError, UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.events_read import EventsRead
from unlit.modules.runstore.domain.journal import JOURNAL_NAME, EventKind
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Run, StoryRun, SubtaskRun

RUN_A, RUN_B, RUN_C = "run-2026-10-07-01", "run-2026-10-07-02", "run-2026-10-07-03"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TS = "2026-10-07T12:00:00Z"

KINDS = get_args(EventKind)
HEAD = 2 * len(KINDS)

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
) -> DbEventsReader:
    """A reader of `root`'s database whose client is never connected; the keywords replace the real collaborators."""
    client = _client(root)
    return DbEventsReader(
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
    """`RUN_A`'s events in `repo`, one of each kind of `EventKind`, each followed by a `RUN_B` event in `other`:
    `RUN_A`'s rows hold the odd `seq`s, `RUN_B`'s the even ones, and the head is `RUN_B`'s."""
    planted: list[Planted] = []
    for n, kind in enumerate(KINDS):
        planted += [(RUN_A, "repo", kind, {"n": n}), (RUN_B, "other", "run_upsert", {"n": n})]
    rows = _plant(root, planted)
    return rows[0::2], rows[1::2]


def _escalation_mix(root: Path) -> list[EventRow]:
    """Seven events of two runs in two projects. The escalations are rows 1 (`RUN_A`, repo), 3 (`RUN_B`, other) and 5
    (`RUN_A`, repo). A `story_upsert` or `phase_upsert` saying escalated is not one, and neither is another status."""
    return _plant(root, [
        (RUN_A, "repo", "run_upsert", {"status": "running"}),
        (RUN_A, "repo", "run_upsert", {"status": "escalated"}),
        (RUN_A, "repo", "story_upsert", {"status": "escalated"}),
        (RUN_B, "other", "run_upsert", {"status": "escalated"}),
        (RUN_B, "other", "phase_upsert", {"status": "escalated"}),
        (RUN_A, "repo", "run_upsert", {"status": "escalated"}),
        (RUN_B, "other", "run_upsert", {"status": "done"}),
    ])


def _none_escalated(root: Path) -> list[EventRow]:
    return _plant(root, [(RUN_A, "repo", "run_upsert", {"status": "running"})])


def _runs_row(root: Path, run_id: str) -> None:
    """A `runs` row of `run_id` in the first project, with no event."""
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute(
            "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at, config)"
            " VALUES ((SELECT MIN(id) FROM projects), ?, 'milestone', '/runs-repo', 'main', 'm1/', 'started', ?, '{}')",
            (run_id, NOW.isoformat()),
        )
        connection.commit()


def _count(root: Path, sql: str) -> int:
    with closing(sqlite3.connect(_db(root))) as connection:
        return connection.execute(sql).fetchone()[0]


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


def _closed(connection: sqlite3.Connection) -> bool:
    try:
        connection.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def _unknown(run_id: str) -> str:
    return f"run {run_id!r} is not in the projection (`unlit runs --all-projects` lists the ones that are)"


def _open_store(root: Path, repo: Path, run_id: str) -> DbRunStore:
    client = _client(root)
    return DbRunStore.open(
        client, RunsDatabase(_db(root), RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), _Clock(), BusyRetry(),
        repo, run_id, NOW,
    )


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

    def read_last(
        self,
        *,
        limit: int | None = None,
        before_seq: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        _note(self.notes, "read_last", connection)
        return super().read_last(limit=limit, before_seq=before_seq, run_id=run_id, project_id=project_id, connection=connection)

    def read_escalations(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        _note(self.notes, "read_escalations", connection)
        return super().read_escalations(after_seq=after_seq, limit=limit, project_id=project_id, connection=connection)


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
    """`RunsDatabase` keeping every connection `open_db_for_reading` returned."""

    def __init__(self, path: Path) -> None:
        super().__init__(path, RandomIds())
        self.opened: list[sqlite3.Connection] = []

    def open_db_for_reading(self) -> sqlite3.Connection:
        connection = super().open_db_for_reading()
        self.opened.append(connection)
        return connection


def test_a_runs_lines_in_gseq_order_with_head(tmp_path):
    a_rows, b_rows = _interleaved(tmp_path)
    read = _reader(tmp_path).read_run(RUN_A, None, None, None, None)
    assert (read, [row.kind for row in read.rows]) == (EventsRead(b_rows[-1].seq, tuple(a_rows)), list(KINDS))


def _forward_pages(reader: DbEventsReader, size: int) -> list[EventRow]:
    """Every row of `RUN_A`, page by page of `size`, each page after the last `seq` of the one before."""
    seen: list[EventRow] = []
    after = None
    for _ in range(50):
        page = list(reader.read_run(RUN_A, after, size, None, None).rows)
        if not page:
            return seen
        seen += page
        after = page[-1].seq
    raise AssertionError("paging never ended")


def _backward_pages(reader: DbEventsReader, size: int) -> list[EventRow]:
    """Every row of `RUN_A`: the last `size` by `tail`, then page by page of `size` before the first `seq` of the one
    before, put back in ascending order."""
    pages: list[list[EventRow]] = []
    page = list(reader.read_run(RUN_A, None, None, size, None).rows)
    for _ in range(50):
        if not page:
            return [row for earlier in reversed(pages) for row in earlier]
        pages.append(page)
        page = list(reader.read_run(RUN_A, None, size, None, page[0].seq).rows)
    raise AssertionError("paging never ended")


def _window(after_seq, limit, tail, before_seq):
    return lambda reader, a: list(reader.read_run(RUN_A, after_seq, limit, tail, before_seq).rows)


@pytest.mark.parametrize("window, expected", [
    pytest.param(lambda reader, a: _forward_pages(reader, 3), lambda a: a, id="pages-without-gap-or-repeat"),
    pytest.param(lambda reader, a: list(reader.read_run(RUN_A, a[3].seq, 2, None, None).rows), lambda a: a[4:6], id="after-seq-mid"),
    pytest.param(_window(HEAD, None, None, None), lambda a: [], id="after-seq-at-head"),
    pytest.param(_window(999, None, None, None), lambda a: [], id="after-seq-beyond-head"),
    pytest.param(_window(None, 2, None, None), lambda a: a[:2], id="limit"),
])
def test_the_forward_window(tmp_path, window, expected):
    a_rows, _ = _interleaved(tmp_path)
    assert window(_reader(tmp_path), a_rows) == expected(a_rows)


@pytest.mark.parametrize("tail, expected", [
    pytest.param(3, lambda a: a[-3:], id="last-n-ascending"),
    pytest.param(50, lambda a: a, id="larger-than-the-run"),
    pytest.param(1, lambda a: a[-1:], id="one-is-the-last"),
])
def test_the_tail_window(tmp_path, tail, expected):
    a_rows, _ = _interleaved(tmp_path)
    assert list(_reader(tmp_path).read_run(RUN_A, None, None, tail, None).rows) == expected(a_rows)


def _before(limit: int | None, before_seq: Callable[[list[EventRow]], int]):
    return lambda reader, a: list(reader.read_run(RUN_A, None, limit, None, before_seq(a)).rows)


@pytest.mark.parametrize("window, expected", [
    pytest.param(_before(None, lambda a: a[4].seq), lambda a: a[:4], id="every-earlier-strictly"),
    pytest.param(_before(2, lambda a: a[6].seq), lambda a: a[4:6], id="nearest-k"),
    pytest.param(_before(None, lambda a: a[4].seq - 1), lambda a: a[:4], id="at-another-runs-gseq"),
    pytest.param(_before(None, lambda a: 1), lambda a: [], id="before-seq-one-is-empty"),
    pytest.param(_before(None, lambda a: 999), lambda a: a, id="above-head-is-everything"),
    pytest.param(lambda reader, a: _backward_pages(reader, 3), lambda a: a, id="tail-then-before-pages-back"),
    pytest.param(_before(2, lambda a: a[-1].seq), lambda a: a[-3:-1], id="with-limit-alone"),
])
def test_the_backward_window(tmp_path, window, expected):
    a_rows, _ = _interleaved(tmp_path)
    assert window(_reader(tmp_path), a_rows) == expected(a_rows)


@pytest.mark.parametrize("window", [
    pytest.param((None, None, None, None), id="forward"),
    pytest.param((None, None, 3, None), id="tail"),
    pytest.param((None, 2, None, 5), id="before-seq"),
])
def test_a_known_run_without_events_is_an_empty_page(tmp_path, window):
    _, b_rows = _interleaved(tmp_path)
    _runs_row(tmp_path, RUN_C)
    assert _reader(tmp_path).read_run(RUN_C, *window) == EventsRead(b_rows[-1].seq, ())


def test_a_run_known_only_by_events_is_listed(tmp_path):
    a_rows, _ = _interleaved(tmp_path)
    read = _reader(tmp_path).read_run(RUN_A, None, None, None, None)
    assert (_count(tmp_path, "SELECT COUNT(*) FROM runs"), list(read.rows)) == (0, a_rows)


@pytest.mark.parametrize("window", [
    pytest.param((None, None, None, None), id="forward"),
    pytest.param((None, None, 3, None), id="tail"),
    pytest.param((None, 2, None, 5), id="before-seq"),
])
def test_an_unknown_run_is_refused(tmp_path, window):
    _interleaved(tmp_path)
    database = _Watched(_db(tmp_path))
    with pytest.raises(UnknownRunError) as caught:
        _reader(tmp_path, database=database).read_run(RUN_C, *window)
    assert (str(caught.value), _closed(database.opened[0])) == (_unknown(RUN_C), True)


@pytest.mark.parametrize("window", [
    pytest.param((None, None, None, None), id="forward"),
    pytest.param((None, None, 50, None), id="tail"),
])
def test_nothing_committed_after_the_head_is_seen(tmp_path, window):
    a_rows, b_rows = _interleaved(tmp_path)
    late: list[EventRow] = []

    def commit_one() -> None:
        late.extend(_plant(tmp_path, [(RUN_A, "repo", "run_upsert", {"late": True})]))

    with _held_open(tmp_path):
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, commit_one)).read_run(RUN_A, *window)
        after = _reader(tmp_path).read_run(RUN_A, *window)
    assert during == EventsRead(b_rows[-1].seq, tuple(a_rows))
    assert after == EventsRead(late[0].seq, (*a_rows, late[0]))


def test_the_run_check_is_inside_the_snapshot(tmp_path):
    _plant(tmp_path, [(RUN_B, "other", "run_upsert", {"n": 0})])
    first: list[EventRow] = []

    def commit_a() -> None:
        first.extend(_plant(tmp_path, [(RUN_A, "repo", "run_upsert", {"n": 1})]))

    with _held_open(tmp_path):
        with pytest.raises(UnknownRunError):
            _reader(tmp_path, events=lambda client: _AfterHead(client, commit_a)).read_run(RUN_A, None, None, None, None)
        after = _reader(tmp_path).read_run(RUN_A, None, None, None, None)
    assert after == EventsRead(first[0].seq, (first[0],))


def test_escalations_of_every_run_in_gseq_order(tmp_path):
    rows = _escalation_mix(tmp_path)
    assert _reader(tmp_path).read_escalations(None, None, None) == EventsRead(rows[-1].seq, (rows[1], rows[3], rows[5]))


def _escalation_pages(reader: DbEventsReader, size: int) -> list[list[EventRow]]:
    """Every escalation, page by page of `size`, each page after the last `seq` of the one before."""
    pages: list[list[EventRow]] = []
    after = None
    for _ in range(50):
        page = list(reader.read_escalations(None, after, size).rows)
        if not page:
            return pages
        pages.append(page)
        after = page[-1].seq
    raise AssertionError("paging never ended")


@pytest.mark.parametrize("seed, page, expected", [
    pytest.param(
        _escalation_mix, lambda reader, rows: _escalation_pages(reader, 1), lambda rows: [[rows[1]], [rows[3]], [rows[5]]],
        id="by-last-gseq",
    ),
    pytest.param(
        _escalation_mix, lambda reader, rows: reader.read_escalations(None, rows[5].seq, None),
        lambda rows: EventsRead(rows[-1].seq, ()), id="after-head-is-empty",
    ),
    pytest.param(
        _none_escalated, lambda reader, rows: reader.read_escalations(None, None, None),
        lambda rows: EventsRead(rows[-1].seq, ()), id="none-escalated-is-empty",
    ),
])
def test_escalations_page_forward(tmp_path, seed, page, expected):
    rows = seed(tmp_path)
    assert page(_reader(tmp_path), rows) == expected(rows)


def _symlink_to_other(root: Path) -> Path:
    (root / "link").symlink_to(root / "other")
    return root / "link"


def _never_ran(root: Path) -> Path:
    (root / "never").mkdir()
    return root / "never"


def _a_file(root: Path) -> Path:
    (root / "f").write_text("x", encoding="utf-8")
    return root / "f"


@pytest.mark.parametrize("spelling, expected", [
    pytest.param(lambda root: root / "other", lambda rows: (rows[3],), id="narrows-head-machine-wide"),
    pytest.param(lambda root: root / "repo" / ".." / "other", lambda rows: (rows[3],), id="dotdot-spelling"),
    pytest.param(_symlink_to_other, lambda rows: (rows[3],), id="symlink-spelling"),
    pytest.param(lambda root: root / "repo", lambda rows: (rows[1], rows[5]), id="the-other-project"),
    pytest.param(_never_ran, lambda rows: (), id="unrecorded-is-empty"),
    pytest.param(lambda root: root / "missing", lambda rows: (), id="missing-is-empty"),
    pytest.param(_a_file, lambda rows: (), id="a-file-is-empty"),
])
def test_escalations_of_one_project(tmp_path, spelling, expected):
    rows = _escalation_mix(tmp_path)
    assert _reader(tmp_path).read_escalations(spelling(tmp_path), None, None) == EventsRead(rows[-1].seq, expected(rows))


def test_no_escalation_committed_after_the_head_is_seen(tmp_path):
    rows = _escalation_mix(tmp_path)
    late: list[EventRow] = []

    def escalate() -> None:
        late.extend(_plant(tmp_path, [(RUN_B, "other", "run_upsert", {"status": "escalated"})]))

    with _held_open(tmp_path):
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, escalate)).read_escalations(None, None, None)
        after = _reader(tmp_path).read_escalations(None, None, None)
    assert during == EventsRead(rows[-1].seq, (rows[1], rows[3], rows[5]))
    assert after == EventsRead(late[0].seq, (rows[1], rows[3], rows[5], late[0]))


@pytest.mark.parametrize("read, outcome, expected", [
    pytest.param(
        lambda reader, root: reader.read_run(RUN_A, None, None, None, None),
        pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_A))), None, id="run",
    ),
    pytest.param(lambda reader, root: reader.read_escalations(None, None, None), nullcontext(), EventsRead(0, ()), id="escalations"),
    pytest.param(
        lambda reader, root: reader.read_escalations(root / "repo", 2, 5), nullcontext(), EventsRead(0, ()),
        id="escalations-project",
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
    pytest.param(lambda reader: reader.read_run(RUN_A, None, None, None, None), id="run"),
    pytest.param(lambda reader: reader.read_escalations(None, None, None), id="escalations"),
])
def test_a_newer_schema_is_refused_and_left_alone(tmp_path, read):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        read(_reader(tmp_path))
    assert _db(tmp_path).read_bytes() == before


@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda reader, root: reader.read_run(RUN_A, 1, 2, None, None), ["head", "run_known", "read"], id="forward"),
    pytest.param(lambda reader, root: reader.read_run(RUN_A, None, None, 2, None), ["head", "run_known", "read_last"], id="tail"),
    pytest.param(lambda reader, root: reader.read_run(RUN_A, None, 2, None, 9), ["head", "run_known", "read_last"], id="before-seq"),
    pytest.param(lambda reader, root: reader.read_escalations(None, None, None), ["head", "read_escalations"], id="escalations"),
    pytest.param(
        lambda reader, root: reader.read_escalations(root / "repo", None, None), ["head", "lookup", "read_escalations"],
        id="escalations-project",
    ),
])
def test_one_connection_and_every_read_inside_its_transaction(tmp_path, read, expected):
    _interleaved(tmp_path)
    notes: Notes = []
    database = _Watched(_db(tmp_path))
    reader = _reader(
        tmp_path,
        database=database,
        queries=lambda client: _NotedQueries(client, notes),
        events=lambda client: _NotedEvents(client, notes),
        projects=lambda client: _NotedProjects(client, notes),
    )
    read(reader, tmp_path)
    assert len(database.opened) == 1
    assert notes == [(name, database.opened[0], True) for name in expected]


@pytest.mark.parametrize("read, events, outcome", [
    pytest.param(lambda reader, root: reader.read_run(RUN_A, None, None, None, None), DbEvents, nullcontext(), id="listed"),
    pytest.param(lambda reader, root: reader.read_run(RUN_C, None, None, None, None), DbEvents, nullcontext(), id="empty"),
    pytest.param(
        lambda reader, root: reader.read_run("run-none", None, None, None, None), DbEvents, pytest.raises(UnknownRunError),
        id="unknown-run",
    ),
    pytest.param(
        lambda reader, root: reader.read_escalations(root / "never", None, None), DbEvents, nullcontext(),
        id="unrecorded-project",
    ),
    pytest.param(
        lambda reader, root: reader.read_run(RUN_A, None, None, None, None), _ReadRaises,
        pytest.raises(RuntimeError, match="read failed"), id="a-reader-raises",
    ),
])
def test_the_connection_is_closed_on_every_path(tmp_path, read, events, outcome):
    _interleaved(tmp_path)
    _runs_row(tmp_path, RUN_C)
    (tmp_path / "never").mkdir()
    database = _Watched(_db(tmp_path))
    with outcome:
        read(_reader(tmp_path, database=database, events=events), tmp_path)
    assert (len(database.opened), _closed(database.opened[0])) == (1, True)


def test_reading_writes_nothing(tmp_path):
    a_rows, _ = _interleaved(tmp_path)
    _escalation_mix(tmp_path)
    _runs_row(tmp_path, RUN_C)
    tables, files = _tables(tmp_path), _files(tmp_path)
    reader = _reader(tmp_path)
    reads = [
        reader.read_run(RUN_A, None, None, None, None),
        reader.read_run(RUN_A, a_rows[2].seq, 2, None, None),
        reader.read_run(RUN_A, None, None, 3, None),
        reader.read_run(RUN_A, None, 2, None, a_rows[5].seq),
        reader.read_run(RUN_C, None, None, None, None),
        reader.read_escalations(None, None, None),
        reader.read_escalations(tmp_path / "other", None, 1),
    ]
    assert [len(read.rows) for read in reads] == [len(a_rows) + 4, 2, 3, 2, 0, 3, 1]
    assert (_tables(tmp_path), _files(tmp_path)) == (tables, files)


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
    read = _reader(tmp_path).read_run(RUN_A, None, None, None, None)
    assert [(row.run_seq, row.kind) for row in read.rows] == [(1, "run_upsert"), (2, "story_upsert"), (3, "subtask_upsert")]
    assert (journals_before, sorted(tmp_path.rglob(JOURNAL_NAME)), read.head) == ([], [], 3)
