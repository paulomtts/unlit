import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor

TS = "2026-10-07T12:00:00+00:00"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

LATER = NOW + timedelta(minutes=1)

RUN, OTHER = "run-a", "run-b"

P, Q = 1, 2

FLOOR = TurnFloor(phase="spec", loop=1, source_run="run-earlier", floor=3)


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
    connection.commit()
    assert found == (P, Q)
    return found


def _save(
    checkpoints: DbCheckpoints,
    connection: sqlite3.Connection,
    run_id: str,
    card_id: str,
    *,
    reason: str,
    saved_at: datetime,
    workflow: str = "task",
    project_id: int = P,
    floor: TurnFloor | None = None,
) -> Checkpoint:
    checkpoint = checkpoints.insert_checkpoint(
        run_id,
        card_id,
        project_id=project_id,
        workflow=workflow,
        digest="d",
        reason=reason,
        agent={},
        saved_at=saved_at,
        floor=floor,
    )
    connection.commit()
    return checkpoint


def _count(connection: sqlite3.Connection, table: str) -> int:
    return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def _seed_run(connection: sqlite3.Connection, run_id: str, status: str, *, project_id: int = P) -> None:
    connection.execute(
        "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at, config,"
        " milestone_id) VALUES (?, ?, 'task', '/repo', 'main', 'unlit/', ?, NULL, '{}', NULL)",
        (project_id, run_id, status),
    )
    connection.commit()


def test_insert_checkpoint_numbers_rows_per_card_and_writes_a_floor_only_when_given(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    checkpoints = DbCheckpoints(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        first = checkpoints.insert_checkpoint(
            RUN, "card-a", project_id=P, workflow="task", digest="d1", reason="turn", agent={"b": 1, "a": [2]}, saved_at=NOW
        )
        open_after = connection.in_transaction
        before = _count(seen, "checkpoints")
        second = checkpoints.insert_checkpoint(
            RUN,
            "card-a",
            project_id=P,
            workflow="task",
            digest="d1",
            reason="parked",
            agent={},
            saved_at=LATER,
            floor=FLOOR,
        )
        connection.commit()
        stored = seen.execute("SELECT agent FROM checkpoints WHERE seq = 0").fetchone()[0]
        floors = [
            tuple(row)
            for row in seen.execute("SELECT run_id, card_id, seq, phase, loop, source_run, floor FROM checkpoint_floors")
        ]
        latest = DbCheckpoints(observer).latest_checkpoint(RUN, "card-a")
    assert (first.seq, second.seq, first.floor, first.agent, open_after, before) == (
        0,
        1,
        None,
        {"a": [2], "b": 1},
        True,
        0,
    )
    assert (stored, floors, latest) == ('{"a": [2], "b": 1}', [(RUN, "card-a", 1, "spec", 1, "run-earlier", 3)], second)


def test_insert_checkpoint_returns_the_decoded_agent_not_the_callers_dict(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    agent = {"turns": [1, 2], "model": "m"}
    with store.connect() as connection:
        _projects(connection)
        saved = DbCheckpoints(store).insert_checkpoint(
            RUN, "card-a", project_id=P, workflow="task", digest="d", reason="turn", agent=agent, saved_at=NOW
        )
    equal, same = saved.agent == agent, saved.agent is agent
    agent["turns"].append(3)
    assert (equal, same, saved.agent) == (True, False, {"model": "m", "turns": [1, 2]})


def test_seq_counts_per_run_and_card(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        found = [
            _save(checkpoints, connection, run_id, card_id, reason="turn", saved_at=NOW).seq
            for run_id, card_id in ((RUN, "card-a"), (RUN, "card-a"), (RUN, "card-b"), (OTHER, "card-a"))
        ]
    assert found == [0, 1, 0, 0]


@pytest.mark.parametrize("reason, floor", [
    pytest.param("bogus", None, id="unknown-reason"),
    pytest.param("turn", TurnFloor("spec", 1, RUN, -1), id="negative-floor"),
])
def test_insert_checkpoint_leaves_a_refused_row_for_the_caller_to_roll_back(
    tmp_path: Path, reason: str, floor: TurnFloor | None
):
    writer, observer = _pair(tmp_path)
    checkpoints = DbCheckpoints(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            checkpoints.insert_checkpoint(
                RUN, "card-a", project_id=P, workflow="task", digest="d", reason=reason, agent={}, saved_at=NOW, floor=floor
            )
        open_after = connection.in_transaction
        connection.rollback()
        counts = [_count(on, table) for on in (connection, seen) for table in ("checkpoints", "checkpoint_floors")]
        next_seq = _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW).seq
    assert (open_after, counts, next_seq) == (True, [0, 0, 0, 0], 0)


def test_insert_checkpoint_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            DbCheckpoints(store).insert_checkpoint(
                RUN, "card-a", project_id=999, workflow="task", digest="d", reason="turn", agent={}, saved_at=NOW
            )


def test_insert_checkpoint_writes_project_id_on_checkpoint_and_floor(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _save(DbCheckpoints(writer), connection, RUN, "card-a", reason="turn", saved_at=NOW, project_id=Q, floor=FLOOR)
        found = [[row[0] for row in seen.execute(f"SELECT project_id FROM {table}")] for table in ("checkpoints", "checkpoint_floors")]
    assert found == [[Q], [Q]]


def test_a_write_outside_a_callers_block_leaves_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
    saved = checkpoints.insert_checkpoint(
        RUN, "card-a", project_id=P, workflow="task", digest="d", reason="turn", agent={}, saved_at=NOW
    )
    assert (saved.seq, checkpoints.latest_checkpoint(RUN, "card-a")) == (0, None)


def test_checkpoint_readers(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        turn = _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
        escalated = _save(checkpoints, connection, RUN, "card-a", reason="escalated", saved_at=LATER)
        _save(checkpoints, connection, OTHER, "card-b", reason="done", saved_at=LATER)
        found = (
            checkpoints.latest_checkpoint(RUN, "card-a"),
            checkpoints.latest_turn_checkpoint(RUN, "card-a"),
            checkpoints.latest_open_checkpoint("card-a", "task"),
            checkpoints.latest_open_checkpoint("card-a", "other"),
            checkpoints.latest_open_checkpoint("card-b", "task"),
            checkpoints.checkpoint_cards(RUN),
            checkpoints.checkpoint_cards(OTHER),
            connection.in_transaction,
        )
    assert found == (escalated, turn, escalated, None, None, [("card-a", "task")], [("card-b", "task")], False)


def test_the_readers_return_none_or_nothing_for_an_unknown_card_or_run(tmp_path: Path):
    checkpoints = DbCheckpoints(_client(tmp_path / "runs.db"))
    found = (
        checkpoints.latest_checkpoint(RUN, "card-a"),
        checkpoints.latest_turn_checkpoint(RUN, "card-a"),
        checkpoints.latest_open_checkpoint("card-a", "task"),
        checkpoints.checkpoint_cards(RUN),
    )
    assert found == (None, None, None, [])


def test_latest_checkpoint_carries_its_floor(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
        _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW, floor=FLOOR)
        _save(checkpoints, connection, RUN, "card-a", reason="parked", saved_at=NOW)
        latest = checkpoints.latest_checkpoint(RUN, "card-a")
        turn = checkpoints.latest_turn_checkpoint(RUN, "card-a")
    assert (latest.seq, latest.floor, turn.seq, turn.floor) == (2, None, 1, FLOOR)


def _save_all(checkpoints: DbCheckpoints, connection: sqlite3.Connection, rows: list[tuple[str, str, str, str]]) -> None:
    for run_id, card_id, workflow, reason in rows:
        _save(checkpoints, connection, run_id, card_id, reason=reason, saved_at=NOW, workflow=workflow)


def test_checkpoint_cards_lists_each_card_and_workflow_once_in_order(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    rows = [
        (RUN, "card-b", "task", "turn"),
        (RUN, "card-a", "x", "turn"),
        (RUN, "card-a", "task", "turn"),
        (RUN, "card-a", "task", "turn"),
        (RUN, "card-a", "task", "done"),
        (OTHER, "card-c", "task", "turn"),
    ]
    with store.connect() as connection:
        _projects(connection)
        _save_all(checkpoints, connection, rows)
        found = checkpoints.checkpoint_cards(RUN)
    assert found == [("card-a", "task"), ("card-a", "x"), ("card-b", "task")]


def test_latest_open_checkpoint_is_none_once_the_cards_newest_row_is_done(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
        _save(checkpoints, connection, OTHER, "card-a", reason="done", saved_at=LATER, workflow="other")
        found = checkpoints.latest_open_checkpoint("card-a", "task")
    assert found is None


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("cancelled", id="cancelled"),
])
def test_latest_open_checkpoint_is_none_when_the_newest_row_is_in_a_canceled_run(tmp_path: Path, status: str):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_run(connection, RUN, "running")
        _seed_run(connection, OTHER, status)
        _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
        _save(checkpoints, connection, OTHER, "card-a", reason="turn", saved_at=LATER)
        found = checkpoints.latest_open_checkpoint("card-a", "task")
    assert found is None


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("cancelled", id="cancelled"),
])
def test_latest_open_checkpoint_skips_rows_of_a_canceled_run(tmp_path: Path, status: str):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_run(connection, RUN, "running")
        _seed_run(connection, OTHER, status)
        _seed_run(connection, "run-c", "running")
        parked = _save(checkpoints, connection, RUN, "card-a", reason="parked", saved_at=NOW)
        _save(checkpoints, connection, OTHER, "card-a", reason="turn", saved_at=LATER)
        _save(checkpoints, connection, "run-c", "card-a", reason="turn", saved_at=LATER + timedelta(minutes=1), workflow="other")
        found = checkpoints.latest_open_checkpoint("card-a", "task")
    assert found == parked


def _two_runs_newest_later(checkpoints: DbCheckpoints, connection: sqlite3.Connection) -> Checkpoint:
    newest = _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=LATER)
    _save(checkpoints, connection, OTHER, "card-a", reason="turn", saved_at=NOW)
    _save(checkpoints, connection, OTHER, "card-a", reason="turn", saved_at=NOW)
    return newest


def _one_run_same_time(checkpoints: DbCheckpoints, connection: sqlite3.Connection) -> Checkpoint:
    _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
    return _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)


@pytest.mark.parametrize("seed, expected", [
    pytest.param(_two_runs_newest_later, (RUN, 0), id="saved-at-wins"),
    pytest.param(_one_run_same_time, (RUN, 1), id="seq-breaks-a-tie"),
])
def test_latest_open_checkpoint_orders_by_saved_at_then_seq(tmp_path: Path, seed, expected: tuple[str, int]):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        newest = seed(checkpoints, connection)
        found = checkpoints.latest_open_checkpoint("card-a", "task")
    assert (found, (found.run_id, found.seq)) == (newest, expected)


def test_insert_checkpoint_refuses_an_agent_json_cannot_encode_and_writes_nothing(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(TypeError, match="not JSON serializable"):
            checkpoints.insert_checkpoint(
                RUN, "card-a", project_id=P, workflow="task", digest="d", reason="turn", agent={"at": NOW}, saved_at=NOW
            )
        open_after = connection.in_transaction
        next_seq = _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW).seq
    assert (open_after, next_seq) == (False, 0)


def test_a_saved_at_with_an_offset_and_a_nested_agent_read_back_as_saved(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    saved_at = datetime(2026, 10, 7, 14, 0, tzinfo=timezone(timedelta(hours=2)))
    agent = {"note": "café ✓", "turns": [{"n": 1, "ok": True, "cost": 0.5, "tag": None}]}
    with store.connect() as connection:
        _projects(connection)
        checkpoints.insert_checkpoint(
            RUN, "card-a", project_id=P, workflow="task", digest="d", reason="turn", agent=agent, saved_at=saved_at
        )
        connection.commit()
        found = checkpoints.latest_checkpoint(RUN, "card-a")
    assert (found.saved_at, found.saved_at.utcoffset(), found.agent) == (saved_at, timedelta(hours=2), agent)


_READERS = [
    pytest.param(
        lambda checkpoints, connection: checkpoints.latest_checkpoint(RUN, "card-a", connection=connection),
        id="latest_checkpoint",
    ),
    pytest.param(
        lambda checkpoints, connection: checkpoints.latest_turn_checkpoint(RUN, "card-a", connection=connection),
        id="latest_turn_checkpoint",
    ),
    pytest.param(
        lambda checkpoints, connection: checkpoints.latest_open_checkpoint("card-a", "task", connection=connection),
        id="latest_open_checkpoint",
    ),
    pytest.param(
        lambda checkpoints, connection: checkpoints.checkpoint_cards(RUN, connection=connection),
        id="checkpoint_cards",
    ),
]


@pytest.mark.parametrize("read", _READERS)
def test_the_readers_read_through_a_given_connection(tmp_path: Path, read):
    theirs_client = _client(tmp_path / "b" / "runs.db")
    theirs = DbCheckpoints(theirs_client)
    with theirs_client.connect() as connection:
        _projects(connection)
        _save(theirs, connection, RUN, "card-a", reason="turn", saved_at=NOW)
        _save(theirs, connection, RUN, "card-a", reason="parked", saved_at=LATER, floor=FLOOR)
        expected = read(theirs, None)
    theirs_client.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = read(DbCheckpoints(_client(tmp_path / "a" / "runs.db")), given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert found == expected
    assert expected not in (None, [])
    assert (after, (tmp_path / "a").exists()) == ((False, 1), False)
