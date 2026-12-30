import sqlite3
from collections.abc import Callable, Iterable
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.errors import ClaimHeldError, LeaseHeldError
from unlit.modules.runstore.domain.lease_row import ClaimRow, ControlRow, LeaseRow, LeaseTake

TS = "2026-10-07T12:00:00+00:00"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

LATER = NOW + timedelta(minutes=1)

RUN, OTHER, THIRD, FOURTH = "run-a", "run-b", "run-c", "run-d"

P, Q = 1, 2


class _Asked:
    def __init__(self) -> None:
        self.rows: list[LeaseRow] = []

    def __call__(self, row: LeaseRow) -> bool:
        self.rows.append(row)
        return True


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


def _seed_lease(connection: sqlite3.Connection, run_id: str = RUN, *, project_id: int = P, token: str = "t1") -> None:
    connection.execute(
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, ?, 1, 'h', ?, ?, 1)",
        (project_id, run_id, token, TS, TS),
    )
    connection.commit()


def _seed_claim(connection: sqlite3.Connection, key: str, run_id: str, token: str, *, project_id: int = P) -> None:
    connection.execute(
        "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)",
        (project_id, key, run_id, token, TS),
    )
    connection.commit()


def _seed_control(
    connection: sqlite3.Connection,
    seq: int,
    *,
    project_id: int = P,
    run_id: str = RUN,
    lease: str = "t1",
    handled_at: datetime | None = None,
) -> None:
    connection.execute(
        "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
        " VALUES (?, ?, ?, ?, 'pause', ?, ?)",
        (project_id, run_id, seq, lease, TS, None if handled_at is None else handled_at.isoformat()),
    )
    connection.commit()


def _claim_keys(connection: sqlite3.Connection) -> list[str]:
    return [row["key"] for row in connection.execute("SELECT key FROM run_claims ORDER BY key")]


def _claim_rows(connection: sqlite3.Connection, key: str) -> list[tuple[int, str]]:
    rows = connection.execute("SELECT project_id, run_id FROM run_claims WHERE key = ?", (key,))
    return sorted((row[0], row[1]) for row in rows)


def _project_ids(connection: sqlite3.Connection, table: str) -> list[int]:
    return [row[0] for row in connection.execute(f"SELECT project_id FROM {table}")]


def _take_in(
    leases: DbLeases,
    run_id: str,
    *,
    project_id: int,
    token: str,
    claims: Iterable[str] = (),
    is_live: Callable[[LeaseRow], bool] = lambda row: True,
) -> LeaseTake:
    return leases.take_lease(
        run_id, project_id=project_id, token=token, pid=1, host="h", now=NOW, is_live=is_live, claims=claims
    )


def _both_projects_claim(leases: DbLeases, connection: sqlite3.Connection) -> tuple[LeaseRow, LeaseRow]:
    mine = _take_in(leases, RUN, project_id=P, token="ta", claims=["card:k"]).lease
    theirs = _take_in(leases, OTHER, project_id=Q, token="tb", claims=["card:k"]).lease
    connection.commit()
    return mine, theirs


def test_read_leases_lists_every_lease_row_in_run_id_order(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        empty = leases.read_leases()
        _seed_lease(connection, OTHER, token="t2")
        _seed_lease(connection, RUN)
        found = leases.read_leases()
        first = leases.read_lease(RUN)
    assert (empty, [(lease.run_id, lease.token) for lease in found], found[0], first) == (
        [],
        [(RUN, "t1"), (OTHER, "t2")],
        LeaseRow(run_id=RUN, token="t1", pid=1, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True),
        found[0],
    )


def test_read_lease_of_a_run_with_no_lease_is_none(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER)
        found = leases.read_lease(RUN)
    assert found is None


def test_held_claims_are_this_runs_claims_under_this_token_by_key(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_claim(connection, "k2", RUN, "t1")
        _seed_claim(connection, "k1", RUN, "t1")
        _seed_claim(connection, "k3", RUN, "t0")
        _seed_claim(connection, "k4", OTHER, "t1")
        held = leases.held_claims(RUN, "t1")
    assert held == [
        ClaimRow(key="k1", run_id=RUN, token="t1", claimed_at=NOW),
        ClaimRow(key="k2", run_id=RUN, token="t1", claimed_at=NOW),
    ]


@pytest.mark.parametrize("lease, expected", [
    pytest.param(None, [(0, "t1", None), (1, "t1", LATER), (2, "t0", None)], id="every-lease"),
    pytest.param("t0", [(2, "t0", None)], id="one-lease"),
])
def test_control_requests_return_every_request_by_seq_or_one_leases(
    tmp_path: Path, lease: str | None, expected: list[tuple[int, str, datetime | None]]
):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_control(connection, 1, handled_at=LATER)
        _seed_control(connection, 0)
        _seed_control(connection, 2, lease="t0")
        _seed_control(connection, 0, run_id=OTHER)
        rows = leases.control_requests(RUN, lease=lease)
    assert [(row.seq, row.lease, row.handled_at) for row in rows] == expected


def test_take_lease_upserts_the_lease_and_every_claim_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _seed_lease(connection, token="t0")
        displaced = theirs.read_lease(RUN)
        taken = DbLeases(writer).take_lease(
            RUN,
            project_id=P,
            token="t1",
            pid=7,
            host="h2",
            now=LATER,
            is_live=lambda row: False,
            claims=(key for key in ("k1", "k2")),
        )
        open_after = connection.in_transaction
        before = (theirs.read_lease(RUN), _claim_keys(seen))
        connection.commit()
        after = (theirs.read_lease(RUN), [claim.key for claim in theirs.held_claims(RUN, "t1")])
    lease = LeaseRow(run_id=RUN, token="t1", pid=7, host="h2", acquired_at=LATER, heartbeat_at=LATER, accepting=True)
    assert (displaced.token, taken, open_after, before, after) == (
        "t0",
        LeaseTake(lease=lease, displaced=displaced),
        True,
        (displaced, []),
        (lease, ["k1", "k2"]),
    )


def test_take_lease_of_a_free_run_displaces_nothing_and_claims_nothing_by_default(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        taken = DbLeases(writer).take_lease(
            RUN, project_id=P, token="t1", pid=1, host="h", now=NOW, is_live=lambda row: True
        )
        connection.commit()
        found = (DbLeases(observer).read_lease(RUN), _claim_keys(seen))
    assert (taken.displaced, found) == (None, (taken.lease, []))


def test_take_lease_refuses_a_live_lease_under_another_token_and_writes_nothing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _seed_lease(connection, token="t0")
        with pytest.raises(LeaseHeldError) as raised:
            _take_in(DbLeases(writer), RUN, project_id=P, token="t1", claims=["k1"])
        open_after = connection.in_transaction
        connection.rollback()
        found = (DbLeases(observer).read_lease(RUN), _claim_keys(seen))
    assert (raised.value.holder.token, open_after, found[0].token, found[1]) == ("t0", False, "t0", [])


def test_take_lease_retakes_its_own_live_token(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, token="t1")
        taken = leases.take_lease(
            RUN, project_id=P, token="t1", pid=7, host="h2", now=LATER, is_live=lambda row: True
        )
        stored = leases.read_lease(RUN)
    old = LeaseRow(run_id=RUN, token="t1", pid=1, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True)
    new = LeaseRow(run_id=RUN, token="t1", pid=7, host="h2", acquired_at=LATER, heartbeat_at=LATER, accepting=True)
    assert (taken, stored) == (LeaseTake(lease=new, displaced=old), new)


def test_take_lease_refuses_a_key_another_live_run_holds_and_writes_nothing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o1")
        with pytest.raises(ClaimHeldError) as raised:
            _take_in(DbLeases(writer), RUN, project_id=P, token="t1", claims=["k0", "k1"])
        open_after = connection.in_transaction
        connection.rollback()
        found = (DbLeases(observer).read_lease(RUN), _claim_keys(seen))
    assert (raised.value.key, raised.value.holder.run_id, open_after, found) == ("k1", OTHER, False, (None, ["k1"]))


def test_take_lease_checks_the_lease_before_the_claims(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, RUN, token="t0")
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o1")
        with pytest.raises(LeaseHeldError) as raised:
            _take_in(leases, RUN, project_id=P, token="t1", claims=["k1"])
    assert (raised.value.holder.run_id, raised.value.holder.token) == (RUN, "t0")


def test_take_lease_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            _take_in(leases, RUN, project_id=999, token="t1")


def test_take_lease_with_a_repeated_claim_key_stores_it_once(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _take_in(leases, RUN, project_id=P, token="t1", claims=["k1", "k1"])
        held = leases.held_claims(RUN, "t1")
    assert held == [ClaimRow(key="k1", run_id=RUN, token="t1", claimed_at=NOW)]


def test_retaking_a_runs_lease_moves_only_the_claims_it_names_to_the_new_token(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, token="t0")
        _seed_claim(connection, "k1", RUN, "t0")
        _seed_claim(connection, "k2", RUN, "t0")
        _take_in(leases, RUN, project_id=P, token="t1", claims=["k1"], is_live=lambda row: False)
        found = [[claim.key for claim in leases.held_claims(RUN, token)] for token in ("t1", "t0")]
    assert found == [["k1"], ["k2"]]


def test_claim_conflicts_only_looks_within_its_project(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        mine, theirs = _both_projects_claim(leases, connection)
        found = [
            leases.claim_conflicts(["card:k"], project_id=project_id, is_live=lambda row: True, run_id=run_id)
            for project_id, run_id in ((Q, FOURTH), (Q, OTHER), (P, THIRD))
        ]
    assert found == [[("card:k", theirs)], [], [("card:k", mine)]]


def test_claim_conflicts_skip_a_claim_whose_token_left_its_runs_lease_without_asking_is_live(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    asked = _Asked()
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o0")
        _seed_claim(connection, "k2", THIRD, "c0")
        _seed_claim(connection, "k3", OTHER, "o1")
        skipped = leases.claim_conflicts(["k1", "k2"], project_id=P, is_live=asked, run_id=RUN)
        unasked = list(asked.rows)
        held = leases.claim_conflicts(["k3"], project_id=P, is_live=asked, run_id=RUN)
    holder = leases.read_lease(OTHER)
    assert (skipped, unasked, held, asked.rows) == ([], [], [("k3", holder)], [holder])


def test_claim_conflicts_skip_a_dead_lease(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o1")
        found = leases.claim_conflicts(["k1"], project_id=P, is_live=lambda row: False, run_id=RUN)
        open_after = connection.in_transaction
        rows = _claim_rows(connection, "k1")
    assert (found, open_after, rows) == ([], False, [(P, OTHER)])


def test_release_claims_deletes_only_this_tokens_claims_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _seed_claim(connection, "k1", RUN, "t1")
        _seed_claim(connection, "k2", RUN, "t0")
        _seed_claim(connection, "k3", OTHER, "t1")
        DbLeases(writer).release_claims(RUN, "t1")
        open_after = connection.in_transaction
        before = _claim_keys(seen)
        connection.commit()
        after = _claim_keys(seen)
    assert (open_after, before, after) == (True, ["k1", "k2", "k3"], ["k2", "k3"])


def test_beat_moves_only_the_matching_tokens_heartbeat_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    ours, theirs = DbLeases(writer), DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_lease(connection, RUN, token="t1")
        _seed_lease(connection, OTHER, token="t1")
        ours.beat(RUN, "t1", LATER)
        ours.beat(RUN, "t9", LATER + timedelta(minutes=5))
        open_after = connection.in_transaction
        before = theirs.read_lease(RUN).heartbeat_at
        connection.commit()
        after = (theirs.read_lease(RUN).heartbeat_at, theirs.read_lease(OTHER).heartbeat_at)
    assert (open_after, before, after) == (True, NOW, (LATER, NOW))


def test_close_window_stops_accepting_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_lease(connection)
        DbLeases(writer).close_window(RUN, "t1")
        open_after = connection.in_transaction
        before = theirs.read_lease(RUN).accepting
        connection.commit()
        after = theirs.read_lease(RUN).accepting
    assert (open_after, before, after) == (True, True, False)


def test_release_lease_deletes_only_the_holders_row_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    ours, theirs = DbLeases(writer), DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_lease(connection, RUN, token="t1")
        _seed_lease(connection, OTHER, token="o1")
        ours.release_lease(RUN, "t1")
        ours.release_lease(OTHER, "t9")
        open_after = connection.in_transaction
        before = theirs.read_lease(RUN) is not None
        connection.commit()
        after = (theirs.read_lease(RUN), theirs.read_lease(OTHER) is not None)
    assert (open_after, before, after) == (True, True, (None, True))


def test_set_lease_holder_renames_the_holder_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_lease(connection)
        DbLeases(writer).set_lease_holder(RUN, "t1", pid=9, host="h9")
        open_after = connection.in_transaction
        before = theirs.read_lease(RUN)
        connection.commit()
        after = theirs.read_lease(RUN)
    assert (open_after, (before.pid, before.host), (after.pid, after.host)) == (True, (1, "h"), (9, "h9"))


def test_a_write_outside_a_callers_block_leaves_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
    taken = _take_in(leases, RUN, project_id=P, token="t1")
    assert (taken.lease.token, leases.read_lease(RUN)) == ("t1", None)


def test_pending_controls_are_this_tokens_unhandled_requests_by_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        _seed_control(connection, 1, handled_at=NOW)
        _seed_control(connection, 2, lease="t0")
        _seed_control(connection, 3)
        _seed_control(connection, 0, run_id=OTHER)
        rows = leases.pending_controls(RUN, "t1")
        open_after = connection.in_transaction
    assert ([row.seq for row in rows], rows[0], open_after) == (
        [0, 3],
        ControlRow(run_id=RUN, seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=None),
        False,
    )


def test_mark_control_handled_marks_only_this_runs_request_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        _seed_control(connection, 0, run_id=OTHER)
        DbLeases(writer).mark_control_handled(RUN, 0, LATER)
        open_after = connection.in_transaction
        before = theirs.control_requests(RUN)[0].handled_at
        connection.commit()
        after = (theirs.control_requests(RUN)[0].handled_at, theirs.control_requests(OTHER)[0].handled_at)
    assert (open_after, before, after) == (True, None, (LATER, None))


def test_mark_control_handled_reports_the_row_it_handled_and_only_once(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        handled = leases.mark_control_handled(RUN, 0, LATER)
        again = leases.mark_control_handled(RUN, 0, LATER + timedelta(minutes=1))
        unknown = leases.mark_control_handled(RUN, 5, LATER)
        connection.commit()
        stamps = [row.handled_at for row in leases.control_requests(RUN)]
    assert (handled, again, unknown, stamps) == (
        ControlRow(run_id=RUN, seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=LATER),
        None,
        None,
        [LATER],
    )


def test_add_control_numbers_requests_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        row = DbLeases(writer).add_control(RUN, project_id=P, lease="t1", command="pause", requested_at=NOW)
        open_after = connection.in_transaction
        before = theirs.control_requests(RUN)
        connection.commit()
        after = theirs.control_requests(RUN)
    assert (row, open_after, before, after) == (
        ControlRow(run_id=RUN, seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=None),
        True,
        [],
        [row],
    )


def test_add_control_numbers_on_from_the_highest_seq_of_its_run(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        _seed_control(connection, 4)
        _seed_control(connection, 7, run_id=OTHER)
        seqs = [
            leases.add_control(run_id, project_id=P, lease="t1", command="cancel", requested_at=LATER).seq
            for run_id in (RUN, OTHER, THIRD)
        ]
    assert seqs == [5, 8, 0]


def test_a_rolled_back_control_request_frees_its_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        first = leases.add_control(RUN, project_id=P, lease="t1", command="pause", requested_at=NOW)
        connection.commit()
        leases.add_control(RUN, project_id=P, lease="t1", command="cancel", requested_at=NOW)
        connection.rollback()
        retried = leases.add_control(RUN, project_id=P, lease="t1", command="cancel", requested_at=LATER)
        connection.commit()
        stored = [(row.seq, row.command) for row in leases.control_requests(RUN)]
    assert (first.seq, retried.seq, stored) == (0, 1, [(0, "pause"), (1, "cancel")])


def test_add_control_refuses_an_unknown_command(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            leases.add_control(RUN, project_id=P, lease="t1", command="explode", requested_at=NOW)
        connection.rollback()
        found = leases.control_requests(RUN)
    assert found == []


def test_add_control_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            leases.add_control(RUN, project_id=999, lease="t1", command="pause", requested_at=NOW)


def test_the_same_claim_key_in_two_projects_does_not_clash(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _both_projects_claim(DbLeases(writer), connection)
        rows = _claim_rows(seen, "card:k")
    assert rows == [(P, RUN), (Q, OTHER)]


def test_a_claim_held_in_the_same_project_is_still_refused(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    leases = DbLeases(writer)
    with writer.connect() as connection:
        _projects(connection)
        _both_projects_claim(leases, connection)
        with pytest.raises(ClaimHeldError) as raised:
            _take_in(leases, THIRD, project_id=P, token="tc", claims=["card:k"])
        connection.rollback()
        third = DbLeases(observer).read_lease(THIRD)
    assert (raised.value.key, raised.value.holder.run_id, third) == ("card:k", RUN, None)


def test_a_dead_claim_is_taken_over_within_its_project_only(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    leases = DbLeases(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _both_projects_claim(leases, connection)
        _take_in(leases, THIRD, project_id=P, token="tc", claims=["card:k"], is_live=lambda row: False)
        connection.commit()
        rows = _claim_rows(seen, "card:k")
    assert rows == [(P, THIRD), (Q, OTHER)]


def test_release_claims_leaves_the_other_projects_key(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    leases = DbLeases(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _both_projects_claim(leases, connection)
        leases.release_claims(RUN, "ta")
        connection.commit()
        rows = _claim_rows(seen, "card:k")
    assert rows == [(Q, OTHER)]


def test_take_lease_and_add_control_write_project_id(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    leases = DbLeases(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _take_in(leases, RUN, project_id=Q, token="t1", claims=["k1", "k2"])
        leases.add_control(RUN, project_id=Q, lease="t1", command="pause", requested_at=NOW)
        connection.commit()
        ids = [_project_ids(seen, table) for table in ("run_leases", "run_claims", "run_controls")]
    assert ids == [[Q], [Q, Q], [Q]]


def test_pending_controls_reads_through_a_given_connection(tmp_path: Path):
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        _seed_control(connection, 1, handled_at=NOW)
        _seed_control(connection, 2)
        _seed_control(connection, 3, lease="t0")
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        rows = DbLeases(_client(tmp_path / "a" / "runs.db")).pending_controls(RUN, "t1", connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert [(row.seq, row.lease) for row in rows] == [(0, "t1"), (2, "t1")]
    assert (after, (tmp_path / "a").exists()) == ((False, 1), False)


@pytest.mark.parametrize("read, expected", [
    pytest.param(
        lambda leases, given: leases.read_lease(RUN, connection=given),
        LeaseRow(run_id=RUN, token="t1", pid=1, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True),
        id="read_lease",
    ),
    pytest.param(
        lambda leases, given: [claim.key for claim in leases.held_claims(RUN, "t1", connection=given)],
        ["branch:b-1", "card:c-1"],
        id="held_claims",
    ),
    pytest.param(
        lambda leases, given: [(row.seq, row.lease) for row in leases.control_requests(RUN, connection=given)],
        [(0, "t1"), (1, "t0")],
        id="control_requests",
    ),
])
def test_each_reader_reads_through_a_given_connection(tmp_path: Path, read, expected):
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        _projects(connection)
        _seed_lease(connection)
        _seed_claim(connection, "card:c-1", RUN, "t1")
        _seed_claim(connection, "branch:b-1", RUN, "t1")
        _seed_claim(connection, "card:old", RUN, "t0")
        _seed_control(connection, 0)
        _seed_control(connection, 1, lease="t0", handled_at=NOW)
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = read(DbLeases(_client(tmp_path / "a" / "runs.db")), given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == (expected, (False, 1), False)


def _all_claims(connection: sqlite3.Connection) -> list[tuple]:
    return [tuple(row) for row in connection.execute("SELECT * FROM run_claims ORDER BY project_id, key")]


def _replace(
    leases: DbLeases,
    claims: Iterable[str],
    *,
    token: str = "t1",
    project_id: int = P,
    now: datetime = LATER,
    is_live: Callable[[LeaseRow], bool] = lambda row: True,
) -> None:
    leases.replace_claims(RUN, project_id=project_id, token=token, now=now, is_live=is_live, claims=claims)


def test_replace_claims_drops_the_keys_left_out_and_adds_the_new_ones(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_claim(connection, "k1", RUN, "t1")
        _seed_claim(connection, "k2", RUN, "t1")
        _seed_claim(connection, "k1", RUN, "t1", project_id=Q)
        _replace(leases, (key for key in ["k2", "k3", "k3"]))
        open_after = connection.in_transaction
        held = leases.held_claims(RUN, "t1")
        k1_rows = _claim_rows(connection, "k1")
    assert open_after is True
    assert held == [
        ClaimRow(key="k1", run_id=RUN, token="t1", claimed_at=NOW),
        ClaimRow(key="k2", run_id=RUN, token="t1", claimed_at=NOW),
        ClaimRow(key="k3", run_id=RUN, token="t1", claimed_at=LATER),
    ]
    assert k1_rows == [(Q, RUN)]


def test_a_key_another_live_run_holds_refuses_and_changes_nothing(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k2", OTHER, "o1")
        _seed_lease(connection, THIRD, token="c1")
        _seed_claim(connection, "k4", THIRD, "c1")
        _seed_claim(connection, "k1", RUN, "t1")
        before = _all_claims(connection)
        with pytest.raises(ClaimHeldError) as raised:
            _replace(leases, ["k0", "k2", "k4"])
        after = _all_claims(connection)
    assert (raised.value.key, raised.value.holder.run_id, raised.value.holder.token) == ("k2", OTHER, "o1")
    assert after == before
    assert [(row[1], row[2]) for row in after] == [("k1", RUN), ("k2", OTHER), ("k4", THIRD)]


def test_a_key_of_a_run_whose_lease_is_not_live_is_taken_over(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o1")
        _seed_lease(connection, RUN, token="t1")
        _seed_claim(connection, "k2", RUN, "t0")
        _seed_claim(connection, "k3", THIRD, "c1")
        _replace(leases, ["k1", "k2", "k3"], is_live=lambda row: False)
        found = [leases.held_claims(run_id, token) for run_id, token in ((RUN, "t0"), (OTHER, "o1"), (THIRD, "c1"))]
        held = leases.held_claims(RUN, "t1")
    assert found == [[], [], []]
    assert held == [ClaimRow(key=key, run_id=RUN, token="t1", claimed_at=LATER) for key in ("k1", "k2", "k3")]


def test_the_same_keys_again_change_nothing(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _replace(leases, ["k1", "k2"], now=NOW)
        first = _all_claims(connection)
        _replace(leases, ["k2", "k1"], now=LATER)
        second = _all_claims(connection)
    assert second == first
    assert [(row[1], row[4]) for row in second] == [("k1", TS), ("k2", TS)]


def test_no_claims_release_every_claim_of_the_token_in_the_project(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_claim(connection, "k1", RUN, "t1")
        _seed_claim(connection, "k2", RUN, "t1")
        _seed_claim(connection, "k3", RUN, "t0")
        _seed_claim(connection, "k1", RUN, "t1", project_id=Q)
        _seed_claim(connection, "k4", OTHER, "t1")
        _replace(leases, [])
        rows = [(row[0], row[1], row[2], row[3]) for row in _all_claims(connection)]
    assert rows == [(P, "k3", RUN, "t0"), (P, "k4", OTHER, "t1"), (Q, "k1", RUN, "t1")]


def test_replace_claims_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            _replace(leases, ["k1"], project_id=999)
