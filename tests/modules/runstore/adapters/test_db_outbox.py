import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast

import pytest

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.comment_row import COMMENT_ATTEMPTS, CommentRow

TS = "2026-10-07T12:00:00+00:00"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

LATER = NOW + timedelta(minutes=1)

RUN, OTHER = "run-a", "run-b"

P, Q = 1, 2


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


def _enqueue(
    outbox: DbOutbox,
    connection: sqlite3.Connection,
    key: str,
    *,
    project_id: int = P,
    run_id: str = RUN,
    card_id: str = "card-a",
    now: datetime = NOW,
) -> None:
    assert outbox.enqueue_comment(project_id=project_id, run_id=run_id, card_id=card_id, key=key, body=f"body {key}", now=now)
    connection.commit()


def _count(connection: sqlite3.Connection) -> int:
    return connection.execute("SELECT COUNT(*) FROM board_comments").fetchone()[0]


def _state(connection: sqlite3.Connection, key: str) -> tuple:
    row = connection.execute(
        "SELECT state, comment_id, failed_attempts, posted_at FROM board_comments WHERE key = ?", (key,)
    ).fetchone()
    return tuple(row)


def _comment(connection: sqlite3.Connection, project_id: int, key: str) -> tuple | None:
    row = connection.execute(
        "SELECT body, state, comment_id, failed_attempts FROM board_comments WHERE project_id = ? AND key = ?",
        (project_id, key),
    ).fetchone()
    return None if row is None else tuple(row)


def _failures(outbox: DbOutbox, key: str, times: int) -> list[int]:
    return [outbox.record_comment_failure(key, project_id=P) for _ in range(times)]


def test_enqueue_comment_queues_a_key_once_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox, theirs = DbOutbox(writer), DbOutbox(observer)
    with writer.connect() as connection, observer.connect():
        _projects(connection)
        first = outbox.enqueue_comment(project_id=P, run_id=RUN, card_id="card-a", key="k1", body="first", now=NOW)
        open_after = connection.in_transaction
        before = theirs.pending_comments()
        connection.commit()
        second = outbox.enqueue_comment(project_id=P, run_id=RUN, card_id="card-a", key="k1", body="second", now=LATER)
        connection.commit()
        after = theirs.pending_comments()
    assert (first, open_after, before, second, after) == (
        True,
        True,
        [],
        False,
        [CommentRow(RUN, "card-a", "k1", "first", "pending", None, 0)],
    )


def test_enqueue_comment_with_no_body_raises_and_leaves_nothing_once_rolled_back(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="NOT NULL constraint failed"):
            DbOutbox(writer).enqueue_comment(
                project_id=P, run_id=RUN, card_id="card-a", key="k1", body=cast(str, None), now=NOW
            )
        connection.rollback()
        counts = (_count(connection), _count(seen))
    assert counts == (0, 0)


def test_enqueue_comment_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            DbOutbox(store).enqueue_comment(project_id=999, run_id=RUN, card_id="card-a", key="k1", body="b", now=NOW)


@pytest.mark.parametrize("filters, expected", [
    pytest.param({}, ["k3", "k1", "k2"], id="no-filter"),
    pytest.param({"run_id": RUN}, ["k3", "k1"], id="by-run"),
    pytest.param({"card_ids": ["card-b"]}, ["k2"], id="by-card"),
    pytest.param({"run_id": RUN, "card_ids": iter(["card-b"])}, [], id="both-anded"),
    pytest.param({"card_ids": []}, [], id="no-cards"),
])
def test_pending_comments_filters_and_orders(tmp_path: Path, filters: dict, expected: list[str]):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1", now=NOW)
        _enqueue(outbox, connection, "k2", run_id=OTHER, card_id="card-b", now=NOW)
        _enqueue(outbox, connection, "k3", now=NOW - timedelta(minutes=1))
        _enqueue(outbox, connection, "k4", now=NOW - timedelta(minutes=2))
        outbox.mark_comment_posted("k4", "c-4", NOW, project_id=P)
        connection.commit()
        keys = [row.key for row in outbox.pending_comments(**filters)]
        open_after = connection.in_transaction
    assert (keys, open_after) == (expected, False)


def test_pending_comments_with_no_card_ids_never_opens_the_database(tmp_path: Path):
    outbox = DbOutbox(_client(tmp_path / "absent" / "runs.db"))
    found = outbox.pending_comments(card_ids=[])
    assert (found, (tmp_path / "absent").exists()) == ([], False)


def test_pending_comments_reads_a_one_shot_card_iterator_once(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        _enqueue(outbox, connection, "k2", card_id="card-b")
        found = [row.key for row in outbox.pending_comments(card_ids=(card for card in ["card-a"]))]
    assert found == ["k1"]


def test_mark_comment_posted_records_the_board_id_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        outbox.mark_comment_posted("k1", "c-9", LATER, project_id=P)
        outbox.mark_comment_posted("nope", "c-0", LATER, project_id=P)
        open_after = connection.in_transaction
        before = _state(seen, "k1")
        connection.commit()
        after = (_state(seen, "k1"), _count(seen))
    assert (open_after, before, after) == (
        True,
        ("pending", None, 0, None),
        (("posted", "c-9", 0, LATER.isoformat()), 1),
    )


def test_record_comment_failure_counts_abandons_at_the_cap_and_keeps_posted_rows(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        _enqueue(outbox, connection, "k2")
        outbox.mark_comment_posted("k2", "c-2", NOW, project_id=P)
        connection.commit()
        first = outbox.record_comment_failure("k1", project_id=P)
        open_after = connection.in_transaction
        before = _state(seen, "k1")[2]
        connection.commit()
        counts = _failures(outbox, "k1", COMMENT_ATTEMPTS - 1)
        posted = _failures(outbox, "k2", COMMENT_ATTEMPTS)
        connection.commit()
        unknown = outbox.record_comment_failure("nope", project_id=P)
        states = (_state(seen, "k1")[0::2], _state(seen, "k2")[0])
        pending = [row.key for row in outbox.pending_comments()]
    assert (first, open_after, before, counts, posted, unknown, states, pending) == (
        1,
        True,
        0,
        [2, 3],
        [1, 2, 3],
        0,
        (("abandoned", 3), "posted"),
        [],
    )


def test_record_comment_failure_on_an_abandoned_row_counts_on_and_it_stays_abandoned(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        _failures(outbox, "k1", COMMENT_ATTEMPTS)
        fourth = outbox.record_comment_failure("k1", project_id=P)
        state = _state(connection, "k1")
    assert (fourth, state[0], state[2]) == (4, "abandoned", 4)


def test_mark_comment_posted_posts_an_abandoned_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        _failures(outbox, "k1", COMMENT_ATTEMPTS)
        outbox.mark_comment_posted("k1", "c-1", LATER, project_id=P)
        state = _state(connection, "k1")
    assert state == ("posted", "c-1", 3, LATER.isoformat())


def test_a_write_outside_a_callers_block_leaves_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
    queued = outbox.enqueue_comment(project_id=P, run_id=RUN, card_id="card-a", key="k1", body="b", now=NOW)
    assert (queued, outbox.pending_comments()) == (True, [])


def test_the_same_comment_key_in_two_projects_queues_twice(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        queued = [
            outbox.enqueue_comment(project_id=project_id, run_id=run_id, card_id="card-a", key="c", body=body, now=now)
            for project_id, run_id, body, now in ((P, RUN, "for A", NOW), (Q, OTHER, "for B", NOW), (P, RUN, "again", LATER))
        ]
        connection.commit()
        found = (_comment(seen, P, "c"), _comment(seen, Q, "c"))
    assert (queued, found) == ([True, True, False], (("for A", "pending", None, 0), ("for B", "pending", None, 0)))


def test_mark_posted_and_record_failure_touch_only_their_project(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _enqueue(outbox, connection, "c", project_id=P, run_id=RUN)
        _enqueue(outbox, connection, "c", project_id=Q, run_id=OTHER)
        outbox.mark_comment_posted("c", "c-1", LATER, project_id=P)
        failures = outbox.record_comment_failure("c", project_id=Q)
        connection.commit()
        found = (_comment(seen, P, "c"), _comment(seen, Q, "c"))
    assert (failures, found) == (1, (("body c", "posted", "c-1", 0), ("body c", "pending", None, 1)))


def test_a_key_only_another_project_has_is_unknown_to_this_one(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _enqueue(outbox, connection, "c", project_id=Q, run_id=OTHER)
        outbox.mark_comment_posted("c", "c-1", LATER, project_id=P)
        failures = outbox.record_comment_failure("c", project_id=P)
        connection.commit()
        found = (_comment(seen, Q, "c"), _comment(seen, P, "c"))
    assert (failures, found) == (0, (("body c", "pending", None, 0), None))


def test_enqueuing_a_posted_key_again_leaves_it_posted(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        outbox.mark_comment_posted("k1", "c-1", LATER, project_id=P)
        again = outbox.enqueue_comment(project_id=P, run_id=RUN, card_id="card-a", key="k1", body="replayed", now=LATER)
        found = (_comment(connection, P, "k1"), outbox.pending_comments())
    assert (again, found) == (False, (("body k1", "posted", "c-1", 0), []))


def test_pending_comments_lists_a_row_once_when_its_card_is_named_twice(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        found = [row.key for row in outbox.pending_comments(card_ids=["card-a", "card-a"])]
    assert found == ["k1"]


def test_pending_comments_reads_through_a_given_connection(tmp_path: Path):
    theirs_client = _client(tmp_path / "b" / "runs.db")
    theirs = DbOutbox(theirs_client)
    with theirs_client.connect() as connection:
        _projects(connection)
        _enqueue(theirs, connection, "k1")
        _enqueue(theirs, connection, "k2", run_id=OTHER, card_id="card-b", now=LATER)
        expected = theirs.pending_comments(run_id=RUN)
    theirs_client.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = DbOutbox(_client(tmp_path / "a" / "runs.db")).pending_comments(run_id=RUN, connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert found == expected == [CommentRow(RUN, "card-a", "k1", "body k1", "pending", None, 0)]
    assert (after, (tmp_path / "a").exists()) == ((False, 1), False)


def test_pending_comments_with_no_card_ids_never_queries_a_given_connection(tmp_path: Path):
    given = sqlite3.connect(tmp_path / "given.db")
    given.close()
    found = DbOutbox(_client(tmp_path / "absent" / "runs.db")).pending_comments(card_ids=[], connection=given)
    assert (found, (tmp_path / "absent").exists()) == ([], False)
