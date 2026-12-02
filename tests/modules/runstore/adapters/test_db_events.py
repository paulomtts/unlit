import json
import sqlite3
import types
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import JournalLine

TS = "2026-10-07T12:00:00+00:00"

NODE_TS = JournalLine.ts_text(datetime(2026, 10, 7, 12, 0, 0, 123456, tzinfo=UTC))

P, Q = 1, 2

ALL = [0, 1, 2, 3, 4]


def _client(path: Path) -> SqliteClient:
    return SqliteClient(path, (Migration(1, SCHEMA),))


def _pair(tmp_path: Path) -> tuple[SqliteClient, SqliteClient]:
    writer, observer = _client(tmp_path / "runs.db"), _client(tmp_path / "runs.db")
    with writer.connect(), observer.connect():
        pass
    return writer, observer


def _project(connection: sqlite3.Connection, repo_dir: str) -> int:
    return connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (repo_dir, TS)).lastrowid


def _projects(connection: sqlite3.Connection) -> tuple[int, int]:
    found = (_project(connection, "/repo"), _project(connection, "/other-repo"))
    assert found == (P, Q)
    return found


def _fields(project_id: int) -> dict[str, Any]:
    return {"project_id": project_id, "run_id": "run-a", "ts": TS, "kind": "phase_started", "payload": {"n": 1}, "source": "live"}


def _insert(events: DbEvents, project_id: int, **overrides: Any) -> EventRow:
    return events.insert(**(_fields(project_id) | overrides))


def _raw_insert(
    connection: sqlite3.Connection,
    project_id: int,
    *,
    run_id: str = "run-a",
    run_seq: int = 1,
    ts: str = NODE_TS,
    kind: str = "run_upsert",
    payload: str = '{"id": "run-a"}',
    source: str = "live",
) -> int:
    return connection.execute(
        "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (project_id, run_id, run_seq, ts, kind, payload, source),
    ).lastrowid


def _inserted(events: DbEvents, rows: list[tuple[str, int, str]]) -> list[EventRow]:
    return [_insert(events, project, run_id=run, kind=kind) for run, project, kind in rows]


def _five_rows(events: DbEvents, connection: sqlite3.Connection) -> list[EventRow]:
    order = [("run-a", P), ("run-b", P), ("run-c", Q), ("run-a", P), ("run-c", Q)]
    rows = [_insert(events, project, run_id=run) for run, project in order]
    connection.commit()
    assert [row.seq for row in rows] == [1, 2, 3, 4, 5]
    return rows


def _escalation_mix(events: DbEvents, connection: sqlite3.Connection) -> list[EventRow]:
    specs = [
        ("run-a", P, "run_upsert", {"status": "running"}),
        ("run-a", P, "run_upsert", {"status": "escalated"}),
        ("run-a", P, "story_upsert", {"status": "escalated"}),
        ("run-b", Q, "subtask_upsert", {"status": "escalated"}),
        ("run-b", Q, "run_upsert", {"status": "escalated"}),
        ("run-b", Q, "phase_upsert", {"status": "escalated"}),
        ("run-c", P, "attempt_upsert", {"status": "escalated"}),
        ("run-c", P, "run_upsert", {"status": "escalated"}),
        ("run-c", P, "run_upsert", {"status": "done"}),
        ("run-a", P, "lease_acquired", {"status": "escalated"}),
    ]
    rows = [_insert(events, project, run_id=run, kind=kind, payload=payload) for run, project, kind, payload in specs]
    connection.commit()
    return rows


def _picked(rows: list[EventRow], indexes: list[int]) -> list[EventRow]:
    return [rows[index] for index in indexes]


def _pages(events: DbEvents, size: int) -> list[list[EventRow]]:
    pages: list[list[EventRow]] = []
    after = 0
    while page := events.read(after_seq=after, limit=size):
        pages.append(page)
        after = page[-1].seq
    return pages


def _stored(connection: sqlite3.Connection, column: str) -> list[object]:
    return [row[0] for row in connection.execute(f"SELECT {column} FROM events ORDER BY seq")]


def test_insert_returns_the_stored_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        minimal = _insert(events, project_id)
        full = events.insert(
            project_id=project_id,
            run_id="run-a",
            ts=TS,
            kind="attempt_finished",
            payload={"exit_code": 0},
            source="imported",
            story_id="story-1",
            card_id="card-1",
            phase="plan",
            attempt=2,
            schema=3,
        )
        read = events.read()
    expected_minimal = EventRow(
        seq=1, project_id=project_id, run_id="run-a", run_seq=1, ts=TS, kind="phase_started", story_id=None,
        card_id=None, phase=None, attempt=None, schema=1, payload={"n": 1}, source="live",
    )
    expected_full = EventRow(
        seq=2, project_id=project_id, run_id="run-a", run_seq=2, ts=TS, kind="attempt_finished", story_id="story-1",
        card_id="card-1", phase="plan", attempt=2, schema=3, payload={"exit_code": 0}, source="imported",
    )
    assert (minimal, full, read) == (expected_minimal, expected_full, [expected_minimal, expected_full])


def test_insert_stores_ts_verbatim(tmp_path: Path):
    stamps = ["2026-10-07T12:00:00.123456+00:00", "2026-10-07T12:00:00Z"]
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        returned = [_insert(events, project_id, ts=stamp).ts for stamp in stamps]
        stored = _stored(connection, "ts")
        read = [row.ts for row in events.read()]
    assert (returned, stored, read) == (stamps, stamps, stamps)


@pytest.mark.parametrize("payload", [
    pytest.param({"zeta": 1, "alpha": {"y": 2, "b": 3}, "mid": [3, 1]}, id="sorted-nested-keys"),
    pytest.param(types.MappingProxyType({"b": 1, "a": 2}), id="a-mapping-proxy"),
    pytest.param({"title": "café ✓ 事件", "items": [{"k": None}, [1, 2.5, True]]}, id="unicode-and-nesting"),
])
def test_insert_stores_the_payload_as_sorted_json(tmp_path: Path, payload: dict[str, Any]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        row = _insert(events, _project(connection, "/repo"), payload=payload)
        stored = _stored(connection, "payload")
        read = events.read()[0].payload
    assert (stored, row.payload, read) == ([json.dumps(dict(payload), sort_keys=True)], dict(payload), dict(payload))


def test_run_seq_counts_per_run_from_one(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _inserted(events, [
            ("run-a", P, "phase_started"), ("run-b", Q, "phase_started"), ("run-a", P, "phase_started"),
            ("run-b", Q, "phase_started"), ("run-a", P, "phase_started"),
        ])
    assert [(row.run_id, row.run_seq) for row in rows] == [("run-a", 1), ("run-b", 1), ("run-a", 2), ("run-b", 2), ("run-a", 3)]


def test_an_explicit_run_seq_is_kept_and_the_next_follows_it(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        kept = _insert(events, project_id, run_seq=7)
        following = _insert(events, project_id)
    assert (kept.run_seq, following.run_seq) == (7, 8)


def test_a_duplicate_run_seq_of_one_run_is_refused(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _insert(events, project_id, run_id="run-a", run_seq=4)
        with pytest.raises(sqlite3.IntegrityError, match=r"UNIQUE constraint failed: events\.run_id, events\.run_seq"):
            _insert(events, project_id, run_id="run-a", run_seq=4)
        elsewhere = _insert(events, project_id, run_id="run-b", run_seq=4)
        read = [(row.run_id, row.run_seq) for row in events.read()]
    assert (elsewhere.run_seq, read) == (4, [("run-a", 4), ("run-b", 4)])


@pytest.mark.parametrize("changes, message", [
    pytest.param({"project_id": None}, "NOT NULL constraint failed: events.project_id", id="no-project-id"),
    pytest.param({"run_id": None}, "NOT NULL constraint failed: events.run_id", id="no-run-id"),
    pytest.param({"ts": None}, "NOT NULL constraint failed: events.ts", id="no-ts"),
    pytest.param({"kind": None}, "NOT NULL constraint failed: events.kind", id="no-kind"),
    pytest.param({"source": "replayed"}, "CHECK constraint failed", id="a-source-outside-live-and-imported"),
    pytest.param({"project_id": 999}, "FOREIGN KEY constraint failed", id="a-project-with-no-row"),
])
def test_insert_refuses_what_the_table_refuses(tmp_path: Path, changes: dict[str, object], message: str):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        with pytest.raises(sqlite3.IntegrityError, match=message):
            events.insert(**(_fields(project_id) | changes))
        head = events.head()
    assert head == 0


def test_seq_is_strictly_increasing_across_runs_and_projects(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _inserted(events, [
            ("run-a", P, "phase_started"), ("run-c", Q, "phase_started"), ("run-b", P, "phase_started"),
            ("run-c", Q, "phase_started"), ("run-a", P, "phase_started"),
        ])
    seqs = [row.seq for row in rows]
    assert seqs == sorted(set(seqs))


def test_an_insert_is_seen_elsewhere_only_once_committed(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbEvents(observer)
    with writer.connect() as connection:
        row = _insert(DbEvents(writer), _project(connection, "/repo"))
        open_after_insert = connection.in_transaction
        own = (DbEvents(writer).head(), DbEvents(writer).read_run("run-a"))
        before = (theirs.head(), theirs.read())
        connection.commit()
        after = (theirs.head(), theirs.read())
    assert (open_after_insert, own, before, after) == (True, (row.seq, [row]), (0, []), (row.seq, [row]))


def test_an_insert_outside_a_callers_block_leaves_no_row(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection:
        project_id = _project(connection, "/repo")
        connection.commit()
    row = _insert(DbEvents(writer), project_id)
    assert (row.seq, DbEvents(writer).head(), DbEvents(observer).head()) == (1, 0, 0)


def test_a_rolled_back_insert_consumes_no_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        first = _insert(events, project_id)
        connection.commit()
        _insert(events, project_id)
        connection.rollback()
        second = _insert(events, project_id)
        connection.commit()
        sequence = connection.execute("SELECT seq FROM sqlite_sequence WHERE name = 'events'").fetchone()[0]
    assert ((second.seq, second.run_seq), sequence) == ((first.seq + 1, first.run_seq + 1), second.seq)


def test_an_unserialisable_payload_raises_and_inserts_nothing(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        before = _insert(events, project_id).seq
        connection.commit()
        with pytest.raises(TypeError):
            _insert(events, project_id, payload={"x": object()})
        open_after = connection.in_transaction
        head = events.head()
    assert (open_after, head) == (False, before)


def test_an_unserialisable_payload_creates_no_database_file(tmp_path: Path):
    path = tmp_path / "runs.db"
    with pytest.raises(TypeError):
        _insert(DbEvents(_client(path)), P, payload={"x": object()})
    assert path.exists() is False


def test_head_is_the_largest_seq_or_zero(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        empty = events.head()
        _projects(connection)
        _insert(events, P, run_id="run-a")
        last = _insert(events, Q, run_id="run-b")
        head = events.head()
    assert (empty, head) == (0, last.seq)


def test_run_ids_list_each_run_once_sorted(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        empty = events.run_ids()
        _projects(connection)
        _inserted(events, [
            ("run-c", P, "phase_upsert"), ("run-a", Q, "run_upsert"), ("run-b", P, "lease_acquired"),
            ("run-c", P, "attempt_upsert"),
        ])
        connection.commit()
        found = events.run_ids()
    assert (empty, found) == ([], ["run-a", "run-b", "run-c"])


@pytest.mark.parametrize("rows, expected", [
    pytest.param([], False, id="an-empty-table"),
    pytest.param([("run-b", P, "run_upsert")], False, id="another-run-only"),
    pytest.param([("run-a", P, "lease_acquired")], True, id="a-lease-row"),
])
def test_has_run_is_true_for_any_row_of_the_run(tmp_path: Path, rows: list[tuple[str, int, str]], expected: bool):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        _inserted(events, rows)
        connection.commit()
        found = events.has_run("run-a")
    assert found is expected


def test_read_run_returns_every_kind_of_one_run_by_run_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        third = _insert(events, P, run_id="run-a", kind="lease_acquired", run_seq=3)
        _insert(events, Q, run_id="run-b", kind="run_upsert")
        first = _insert(events, P, run_id="run-a", kind="run_upsert", run_seq=1)
        second = _insert(events, P, run_id="run-a", kind="phase_upsert", run_seq=2)
        _insert(events, Q, run_id="run-b", kind="story_upsert")
        connection.commit()
        found = events.read_run("run-a")
    assert (found, third.seq < first.seq) == ([first, second, third], True)


def test_read_run_of_an_unknown_run_is_empty(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        empty = events.read_run("run-a")
        _insert(events, _project(connection, "/repo"), run_id="run-b")
        connection.commit()
        other_run_only = events.read_run("run-a")
    assert (empty, other_run_only) == ([], [])


@pytest.mark.parametrize("after_seq, expected", [
    pytest.param(0, ALL, id="after-0"),
    pytest.param(2, [2, 3, 4], id="after-2"),
    pytest.param(5, [], id="after-the-last"),
    pytest.param(15, [], id="past-the-head"),
    pytest.param(-5, ALL, id="negative"),
])
def test_read_returns_the_rows_after_seq_in_order(tmp_path: Path, after_seq: int, expected: list[int]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _five_rows(events, connection)
        found = events.read(after_seq=after_seq)
    assert found == _picked(rows, expected)


def test_read_pages_without_gap_or_repeat(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _five_rows(events, connection)
        pages = _pages(events, 2)
    assert ([len(page) for page in pages], [row for page in pages for row in page]) == ([2, 2, 1], rows)


@pytest.mark.parametrize("arguments, expected", [
    pytest.param({"run_id": "run-a"}, [0, 3], id="run-a"),
    pytest.param({"project_id": Q}, [2, 4], id="the-other-project"),
    pytest.param({"project_id": P}, [0, 1, 3], id="the-project"),
    pytest.param({"run_id": "run-c", "project_id": P}, [], id="run-c-and-the-project"),
    pytest.param({"run_id": "run-a", "project_id": P}, [0, 3], id="run-a-and-the-project"),
    pytest.param({"run_id": "run-a", "after_seq": 1, "limit": 1}, [3], id="run-a-after-1-limit-1"),
])
def test_read_filters_by_run_and_project(tmp_path: Path, arguments: dict[str, Any], expected: list[int]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _five_rows(events, connection)
        found = events.read(**arguments)
    assert found == _picked(rows, expected)


@pytest.mark.parametrize("arguments, expected", [
    pytest.param({}, ALL, id="no-bound-no-limit"),
    pytest.param({"limit": 2}, [3, 4], id="limit-2"),
    pytest.param({"limit": 1}, [4], id="limit-1"),
    pytest.param({"limit": 10}, ALL, id="limit-10"),
    pytest.param({"before_seq": 4}, [0, 1, 2], id="before-4-is-strict"),
    pytest.param({"before_seq": 5, "limit": 2}, [2, 3], id="before-5-limit-2"),
    pytest.param({"before_seq": 1}, [], id="before-1"),
    pytest.param({"before_seq": 0}, [], id="before-0"),
    pytest.param({"before_seq": 1, "limit": 3}, [], id="before-1-limit-3"),
    pytest.param({"before_seq": 0, "limit": 3}, [], id="before-0-limit-3"),
    pytest.param({"run_id": "run-a", "limit": 1}, [3], id="run-a-limit-1"),
    pytest.param({"run_id": "run-a", "limit": 2}, [0, 3], id="run-a-limit-2"),
    pytest.param({"project_id": P, "limit": 2}, [1, 3], id="project-limit-2"),
    pytest.param({"run_id": "run-a", "project_id": P, "limit": 5}, [0, 3], id="run-a-and-project-limit-5"),
    pytest.param({"run_id": "run-c", "project_id": P}, [], id="run-c-and-project"),
    pytest.param({"run_id": "run-a", "before_seq": 4, "limit": 5}, [0], id="run-a-before-4-limit-5"),
])
def test_read_last_returns_the_newest_rows_ascending(tmp_path: Path, arguments: dict[str, Any], expected: list[int]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _five_rows(events, connection)
        found = events.read_last(**arguments)
        everything = events.read()
    assert (found, everything) == (_picked(rows, expected), rows)


def test_run_lines_are_the_runs_node_events_by_run_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        a1 = _insert(events, project_id, run_id="run-a", kind="run_upsert", ts=NODE_TS, payload={"id": "run-a"})
        _insert(events, project_id, run_id="run-b", kind="run_upsert", ts=NODE_TS, payload={"id": "run-b"})
        a2 = _insert(
            events, project_id, run_id="run-a", kind="attempt_upsert", ts=NODE_TS, payload={"n": 1}, story_id="s",
            card_id="c", phase="implement", attempt=1,
        )
        _insert(events, project_id, run_id="run-b", kind="story_upsert", ts=NODE_TS, payload={"card_id": "s"}, story_id="s")
        connection.commit()
        run_a = events.run_lines("run-a")
        run_b = events.run_lines("run-b")
    assert (run_a, [(line.run_id, line.seq) for line in run_b]) == (
        [a1.journal_line(), a2.journal_line()], [("run-b", 1), ("run-b", 2)])


def test_run_lines_order_by_run_seq_not_insert_order(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _insert(events, project_id, kind="story_upsert", ts=NODE_TS, payload={"card_id": "s"}, story_id="s", run_seq=2)
        _insert(events, project_id, kind="run_upsert", ts=NODE_TS, payload={"id": "run-a"}, run_seq=1)
        connection.commit()
        found = [line.event for line in events.run_lines("run-a")]
    assert found == ["run_upsert", "story_upsert"]


def test_run_lines_skip_other_kinds_and_are_empty_for_a_run_without_rows(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _insert(events, project_id, kind="lease_acquired", payload={"token": "t1"})
        kept = _insert(events, project_id, kind="run_upsert", ts=NODE_TS, payload={"id": "run-a"})
        _insert(events, project_id, kind="phase_started")
        connection.commit()
        found = (events.run_lines("run-a"), events.run_lines("run-never"))
    assert found == ([kept.journal_line()], [])


def test_run_lines_name_the_run_and_run_seq_of_a_payload_that_is_not_json(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _raw_insert(connection, project_id, run_seq=1)
        _raw_insert(connection, project_id, run_seq=7, payload="{not json")
        connection.commit()
        with pytest.raises(JournalError) as caught:
            events.run_lines("run-a")
    message = str(caught.value)
    assert ("'run-a'" in message, "run_seq 7" in message, "not JSON" in message, type(caught.value.__cause__)) == (
        True, True, True, json.JSONDecodeError)


def test_run_lines_never_read_a_row_of_another_kind(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _raw_insert(connection, project_id, run_seq=1, kind="lease_acquired", payload="{not json")
        _raw_insert(connection, project_id, run_seq=2)
        connection.commit()
        found = [(line.seq, line.event) for line in events.run_lines("run-a")]
    assert found == [(2, "run_upsert")]


@pytest.mark.parametrize("overrides", [
    pytest.param({"payload": "[1, 2]"}, id="payload-array"),
    pytest.param({"ts": "not a time"}, id="ts-unparseable"),
    pytest.param({"run_seq": 0}, id="run-seq-zero"),
])
def test_run_lines_raise_validation_error_for_a_row_no_journal_line_can_hold(tmp_path: Path, overrides: dict[str, Any]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _raw_insert(connection, _project(connection, "/repo"), **overrides)
        connection.commit()
        with pytest.raises(ValidationError):
            events.run_lines("run-a")


@pytest.mark.parametrize("arguments, expected", [
    pytest.param({}, [1, 4, 7], id="everything"),
    pytest.param({"project_id": P}, [1, 7], id="project-p"),
    pytest.param({"project_id": Q}, [4], id="project-q"),
    pytest.param({"project_id": Q + 100}, [], id="an-unknown-project"),
    pytest.param({"after_seq": 1}, [1, 4, 7], id="after-1"),
    pytest.param({"after_seq": 2}, [4, 7], id="after-2"),
    pytest.param({"after_seq": 8}, [], id="after-8"),
    pytest.param({"after_seq": 20}, [], id="past-the-head"),
])
def test_read_escalations_are_only_run_upserts_whose_status_is_escalated(
    tmp_path: Path, arguments: dict[str, Any], expected: list[int]
):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _escalation_mix(events, connection)
        found = events.read_escalations(**arguments)
    assert found == _picked(rows, expected)


def test_read_escalations_limit_counts_escalations_only(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _inserted(events, [("run-a", project_id, "run_upsert")] * 20)
        escalations = [
            _insert(events, project_id, run_id=run, kind="run_upsert", payload={"status": "escalated"})
            for run in ("run-x", "run-y", "run-z")
        ]
        connection.commit()
        found = (
            events.read_escalations(limit=2),
            events.read_escalations(after_seq=escalations[0].seq, limit=1),
            events.read_escalations(limit=10),
        )
    assert found == (escalations[:2], [escalations[1]], escalations)


def test_read_escalations_return_every_row_of_a_run_escalated_twice(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        first = _insert(events, project_id, kind="run_upsert", payload={"status": "escalated"})
        _insert(events, project_id, kind="phase_upsert", payload={"status": "running"})
        second = _insert(events, project_id, kind="run_upsert", payload={"status": "escalated", "note": "again"})
        connection.commit()
        found = (events.read_escalations(), events.read_escalations(after_seq=first.seq))
    assert found == ([first, second], [second])


@pytest.mark.parametrize("payload", [
    pytest.param({}, id="no-status"),
    pytest.param({"status": None}, id="null"),
    pytest.param({"status": "Escalated"}, id="capitalised"),
    pytest.param({"status": "ESCALATED"}, id="upper"),
    pytest.param({"status": "escalated "}, id="trailing-space"),
    pytest.param({"status": ["escalated"]}, id="list"),
    pytest.param({"status": {"value": "escalated"}}, id="object"),
    pytest.param({"status": True}, id="bool"),
    pytest.param({"run": {"status": "escalated"}}, id="nested"),
])
def test_read_escalations_match_the_status_exactly(tmp_path: Path, payload: dict[str, Any]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _insert(events, project_id, kind="run_upsert", payload=payload)
        match = _insert(events, project_id, run_id="run-b", kind="run_upsert", payload={"status": "escalated"})
        connection.commit()
        found = events.read_escalations()
    assert found == [match]


@pytest.mark.parametrize("payload", [
    pytest.param("{not json", id="not-json"),
    pytest.param('["escalated"]', id="a-json-array"),
    pytest.param('"escalated"', id="a-json-string"),
])
def test_read_escalations_skip_a_row_whose_payload_is_not_json(tmp_path: Path, payload: str):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _raw_insert(connection, project_id, payload=payload)
        match = _insert(events, project_id, run_id="run-b", kind="run_upsert", payload={"status": "escalated"})
        connection.commit()
        found = events.read_escalations()
    assert found == [match]


@pytest.mark.parametrize("method, limit", [
    pytest.param(name, limit, id=f"{name}-{limit}")
    for name in ("read", "read_last", "read_escalations")
    for limit in (0, -1)
])
def test_the_reads_refuse_a_non_positive_limit(tmp_path: Path, method: str, limit: int):
    path = tmp_path / "runs.db"
    with pytest.raises(ValueError, match=f"^limit must be at least 1, got {limit}$"):
        getattr(DbEvents(_client(path)), method)(limit=limit)
    assert path.exists() is False


@pytest.mark.parametrize("call", [
    pytest.param(lambda events: events.read(limit=2), id="read"),
    pytest.param(lambda events: events.head(), id="head"),
    pytest.param(lambda events: events.read_last(limit=2, before_seq=4, run_id="run-a"), id="read_last"),
    pytest.param(lambda events: events.read_escalations(after_seq=1, limit=2, project_id=P), id="read_escalations"),
    pytest.param(lambda events: events.run_ids(), id="run_ids"),
    pytest.param(lambda events: events.has_run("run-a"), id="has_run"),
    pytest.param(lambda events: events.read_run("run-a"), id="read_run"),
    pytest.param(lambda events: events.run_lines("run-a"), id="run_lines"),
])
def test_the_reads_open_no_transaction(tmp_path: Path, call: Callable[[DbEvents], object]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        _five_rows(events, connection)
        _insert(events, P, kind="run_upsert", ts=NODE_TS, payload={"id": "run-a"})
        connection.commit()
        before = connection.in_transaction
        call(events)
        after = connection.in_transaction
    assert (before, after) == (False, False)


def test_run_lines_reads_through_a_given_connection(tmp_path: Path):
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        _projects(connection)
        _raw_insert(connection, P, run_seq=1)
        _raw_insert(connection, P, run_seq=2, kind="lease_acquired", payload='{"token": "t1"}')
        connection.commit()
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        lines = DbEvents(_client(tmp_path / "a" / "runs.db")).run_lines("run-a", connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert [(line.seq, line.event, line.payload) for line in lines] == [(1, "run_upsert", {"id": "run-a"})]
    assert (after, (tmp_path / "a").exists()) == ((False, 1), False)


def test_head_reads_through_a_given_connection(tmp_path: Path):
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        _projects(connection)
        _raw_insert(connection, P, run_seq=1)
        _raw_insert(connection, P, run_seq=2, kind="phase_upsert")
        connection.commit()
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        head = DbEvents(_client(tmp_path / "a" / "runs.db")).head(connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (head, after, (tmp_path / "a").exists()) == (2, (False, 1), False)


@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda events, given: events.read(run_id="run-a", connection=given), [1, 2], id="read"),
    pytest.param(lambda events, given: events.read_last(limit=1, run_id="run-a", connection=given), [2], id="read_last"),
    pytest.param(lambda events, given: events.read_escalations(project_id=P, connection=given), [2], id="read_escalations"),
])
def test_the_reads_run_through_a_given_connection(tmp_path: Path, read, expected):
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        _projects(connection)
        _raw_insert(connection, P, run_seq=1)
        _raw_insert(connection, P, run_seq=2, payload='{"status": "escalated"}')
        connection.commit()
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = read(DbEvents(_client(tmp_path / "a" / "runs.db")), given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert ([row.seq for row in found], after, (tmp_path / "a").exists()) == (expected, (False, 1), False)
