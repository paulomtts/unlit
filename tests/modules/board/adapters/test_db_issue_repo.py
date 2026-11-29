import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.db_issue_repo import DbIssueRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import BlockedCard, Card, Issue, Owner
from unlit.platform.sql.client import Migration, SqliteClient
from unlit.platform.sql.tables.blocked_by import BLOCKED_BY
from unlit.platform.sql.tables.cards import CARDS
from unlit.platform.sql.tables.comments import COMMENTS
from unlit.platform.sql.tables.documents import DOCUMENTS
from unlit.platform.sql.tables.entities import ENTITIES
from unlit.platform.sql.tables.issues import ISSUES
from unlit.platform.sql.tables.projects import PROJECTS
from unlit.platform.sql.tables.refs import REFS
from unlit.platform.sql.tables.tags import TAGS

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
STAMP = "2026-11-28T20:10:15.123456+00:00"
ISSUE = Issue(id="91919191-9191-4919-8919-919191919191", title="Grammar ambiguity", body="details", status="open",
              close_reason=None, created_at=STAMP, updated_at=STAMP)
BARE = Issue(id="92929292-9292-4929-8929-929292929292", title="", body=None, status="open", close_reason=None,
             created_at=STAMP, updated_at=STAMP)


def _card(id: str, title: str) -> Card:
    return Card(id=id, title=title, description=None, status="todo", parent_id=None, created_at=STAMP, updated_at=STAMP)


LOW = _card("c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", "Low")
HIGH = _card("c9c9c9c9-c9c9-4c9c-8c9c-c9c9c9c9c9c9", "High")
FAR = _card("e1e1e1e1-e1e1-4e1e-8e1e-e1e1e1e1e1e1", "Far")


def _plain(path: Path, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql, parameters).fetchall()
    finally:
        connection.close()


def _rows(path: Path) -> tuple[list[tuple], list[tuple], list[tuple]]:
    return (_plain(path, "SELECT id, kind, project_id FROM entities WHERE kind = 'issue' ORDER BY id"),
            _plain(path, "SELECT id FROM issues ORDER BY id"),
            _plain(path, "SELECT card_id, blocks_on_id FROM blocked_by ORDER BY card_id"))


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "unlit.db"


@pytest.fixture
def client(path: Path) -> SqliteClient:
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *BLOCKED_BY, *REFS, *COMMENTS,
                                               *TAGS)),))
    with client.connect() as connection:
        connection.executemany(
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, '2026-01-02T03:04:05+00:00')",
            [(HOME.id, HOME.name, "/r/home"), (AWAY.id, AWAY.name, "/r/away")],
        )
        connection.commit()
    return client


@pytest.fixture
def cards(client: SqliteClient) -> DbCardRepo:
    repo = DbCardRepo(client)
    repo.add(HOME.id, HIGH)
    repo.add(HOME.id, LOW)
    repo.add(AWAY.id, FAR)
    return repo


@pytest.fixture
def repo(client: SqliteClient, cards: DbCardRepo) -> DbIssueRepo:
    return DbIssueRepo(client)


def test_open_writes_the_entity_of_its_project_and_the_issue_row_seen_by_a_plain_connection(repo: DbIssueRepo, path: Path):
    repo.open(HOME.id, ISSUE)
    entity = _plain(path, "SELECT kind, project_id FROM entities WHERE id = ?", ISSUE.id)
    row = _plain(path, "SELECT title, body, status, close_reason, created_at, updated_at FROM issues WHERE id = ?", ISSUE.id)
    assert (entity, row) == ([("issue", HOME.id)], [("Grammar ambiguity", "details", "open", None, STAMP, STAMP)])


def test_open_with_blocks_writes_one_edge_per_card(repo: DbIssueRepo, path: Path):
    repo.open(HOME.id, ISSUE, (HIGH.id, FAR.id, LOW.id))
    assert _rows(path)[2] == [(LOW.id, ISSUE.id), (HIGH.id, ISSUE.id), (FAR.id, ISSUE.id)]


def test_blocks_answers_the_cards_ascending_by_id_with_their_titles_another_projects_included(repo: DbIssueRepo):
    repo.open(HOME.id, ISSUE, (HIGH.id, FAR.id, LOW.id))
    assert repo.blocks(ISSUE.id) == (BlockedCard(LOW.id, "Low"), BlockedCard(HIGH.id, "High"), BlockedCard(FAR.id, "Far"))


def test_blocks_of_an_issue_blocking_nothing_is_empty(repo: DbIssueRepo):
    repo.open(HOME.id, BARE)
    assert repo.blocks(BARE.id) == ()


def test_the_card_graph_sees_the_opened_issue_and_its_edge(repo: DbIssueRepo, cards: DbCardRepo):
    repo.open(HOME.id, ISSUE, (FAR.id,))
    graph = cards.graph()
    assert (graph[ISSUE.id], graph[FAR.id].blocked_by) == (Node(kind="issue", title="Grammar ambiguity", owner=HOME, status="open"),
                                                           (ISSUE.id,))


def test_open_with_a_card_given_twice_raises_and_writes_nothing(repo: DbIssueRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError):
        repo.open(HOME.id, ISSUE, (LOW.id, LOW.id))
    assert _rows(path) == ([], [], [])


def test_open_with_an_id_that_is_no_entity_raises_writes_nothing_and_leaves_no_lock(repo: DbIssueRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.open(HOME.id, ISSUE, (LOW.id, UNKNOWN))
    before = _rows(path)
    repo.open(HOME.id, BARE)
    assert (before, _rows(path)[1]) == (([], [], []), [(BARE.id,)])


def test_open_with_refs_stores_one_explicit_row_each_of_any_project_or_none(repo: DbIssueRepo, path: Path):
    repo.open(HOME.id, ISSUE, (), (LOW.id, FAR.id, UNKNOWN))
    assert _plain(path, "SELECT src_id, dst_id, origin FROM refs ORDER BY dst_id") == [
        (ISSUE.id, UNKNOWN, "explicit"), (ISSUE.id, LOW.id, "explicit"), (ISSUE.id, FAR.id, "explicit")]


def test_open_refused_mid_step_stores_neither_the_issue_nor_its_refs(repo: DbIssueRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.open(HOME.id, ISSUE, (UNKNOWN,), (LOW.id,))
    assert (_rows(path), _plain(path, "SELECT src_id FROM refs")) == (([], [], []), [])


def _issue(id: str, created_at: str, status: str = "open", close_reason: str | None = None) -> Issue:
    return Issue(id=id, title="t", body=None, status=status, close_reason=close_reason, created_at=created_at,
                 updated_at=created_at)


EARLY = _issue("f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1", "2026-11-28T20:10:01+00:00")
LATE = _issue("01010101-0101-4101-8101-010101010101", "2026-11-28T20:10:02+00:00")
TIED = _issue("02020202-0202-4202-8202-020202020202", "2026-11-28T20:10:01+00:00")
SHUT = _issue("03030303-0303-4303-8303-030303030303", "2026-11-28T20:10:03+00:00", "closed", "wontfix")
FOREIGN = _issue("04040404-0404-4404-8404-040404040404", "2026-11-28T20:10:00+00:00")


@pytest.mark.parametrize("status, then", [
    pytest.param(None, (EARLY, TIED, LATE, SHUT), id="by created_at, a tie in insertion order, not by id"),
    pytest.param("open", (EARLY, TIED, LATE), id="open only"),
    pytest.param("closed", (SHUT,), id="closed only, its reason read back"),
    pytest.param("blocked", (), id="a status no issue has"),
])
def test_in_project(repo: DbIssueRepo, status, then):
    for project_id, issue in ((HOME.id, LATE), (HOME.id, EARLY), (AWAY.id, FOREIGN), (HOME.id, SHUT), (HOME.id, TIED)):
        repo.open(project_id, issue)
    assert repo.in_project(HOME.id, status) == then


def test_a_project_with_no_issues_lists_none(repo: DbIssueRepo):
    repo.open(AWAY.id, FOREIGN)
    assert repo.in_project(HOME.id, None) == ()


def test_get_answers_the_issue_as_it_was_opened(repo: DbIssueRepo):
    repo.open(HOME.id, ISSUE)
    repo.open(AWAY.id, BARE)
    assert (repo.get(ISSUE.id), repo.get(BARE.id)) == (ISSUE, BARE)


def _document(path: Path) -> str:
    document_id = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
    connection = sqlite3.connect(path)
    try:
        connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", (document_id, HOME.id))
        connection.execute("INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                           "VALUES (?, ?, 'Notes', 'docs/notes.md', 'notes', 'h', ?, ?)", (document_id, HOME.id, STAMP, STAMP))
        connection.commit()
    finally:
        connection.close()
    return document_id


@pytest.mark.parametrize("issue_id", [
    pytest.param(LOW.id, id="a card id"),
    pytest.param("d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", id="a document id"),
    pytest.param(UNKNOWN, id="an unknown id"),
    pytest.param(ISSUE.id[:8], id="a prefix of an issue's id"),
    pytest.param(f"{ISSUE.id} ", id="an issue's id with a trailing space"),
])
def test_get_answers_none_for_what_is_not_an_issue(repo: DbIssueRepo, path: Path, issue_id):
    repo.open(HOME.id, ISSUE)
    _document(path)
    assert repo.get(issue_id) is None


@pytest.mark.parametrize("changes, then", [
    pytest.param({"title": "Renamed"}, replace(ISSUE, title="Renamed"), id="the title only"),
    pytest.param({"body": ""}, replace(ISSUE, body=""), id="an empty body"),
    pytest.param({"body": None, "updated_at": "2026-12-01T00:00:00+00:00"},
                 replace(ISSUE, body=None, updated_at="2026-12-01T00:00:00+00:00"), id="a body cleared and a stamp"),
    pytest.param({"status": "closed", "close_reason": "wontfix", "updated_at": "2026-12-01T00:00:00+00:00"},
                 replace(ISSUE, status="closed", close_reason="wontfix", updated_at="2026-12-01T00:00:00+00:00"),
                 id="closed with a reason and a stamp"),
])
def test_update_writes_exactly_the_given_columns(repo: DbIssueRepo, changes, then):
    repo.open(HOME.id, ISSUE)
    repo.open(HOME.id, BARE)
    repo.update(ISSUE.id, changes)
    assert (repo.get(ISSUE.id), repo.get(BARE.id)) == (then, BARE)


@pytest.mark.parametrize("changes", [
    pytest.param({"created_at": "t"}, id="a column it does not write, alone"),
    pytest.param({"title": "x", "created_at": "t"}, id="a column it does not write, beside one it does"),
])
def test_a_refused_update_changes_nothing(repo: DbIssueRepo, changes):
    repo.open(HOME.id, ISSUE)
    with pytest.raises(ValueError, match="not a writable issue column"):
        repo.update(ISSUE.id, changes)
    assert repo.get(ISSUE.id) == ISSUE


def test_update_reopens_a_closed_issue_and_clears_its_reason_to_null(repo: DbIssueRepo, path: Path):
    repo.open(HOME.id, SHUT)
    repo.update(SHUT.id, {"status": "open", "close_reason": None, "updated_at": STAMP})
    assert (repo.get(SHUT.id), _plain(path, "SELECT status, close_reason FROM issues WHERE id = ?", SHUT.id)) == (
        replace(SHUT, status="open", close_reason=None, updated_at=STAMP), [("open", None)])


@pytest.mark.parametrize("changes", [
    pytest.param({"close_reason": "meh"}, id="a reason the table refuses"),
    pytest.param({"status": "blocked"}, id="a status the table refuses"),
])
def test_an_update_the_table_refuses_raises_and_changes_nothing(repo: DbIssueRepo, changes):
    repo.open(HOME.id, ISSUE)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        repo.update(ISSUE.id, changes)
    assert repo.get(ISSUE.id) == ISSUE


def test_the_card_graph_sees_a_closed_issue(repo: DbIssueRepo, cards: DbCardRepo):
    repo.open(HOME.id, ISSUE, (LOW.id,))
    repo.update(ISSUE.id, {"status": "closed", "close_reason": "resolved", "updated_at": STAMP})
    assert cards.graph()[ISSUE.id] == Node(kind="issue", title="Grammar ambiguity", owner=HOME, status="closed")


def _write(path: Path, sql: str, rows: list[tuple]) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.executemany(sql, rows)
        connection.commit()
    finally:
        connection.close()


def _kept(path: Path) -> tuple[list[tuple], ...]:
    return (_plain(path, "SELECT id FROM entities WHERE kind = 'issue' ORDER BY id"),
            _plain(path, "SELECT id FROM issues ORDER BY id"),
            _plain(path, "SELECT card_id, blocks_on_id FROM blocked_by ORDER BY card_id, blocks_on_id"),
            _plain(path, "SELECT src_id, dst_id FROM refs ORDER BY src_id, dst_id"),
            _plain(path, "SELECT id FROM comments ORDER BY id"),
            _plain(path, "SELECT entity_id FROM tags ORDER BY entity_id"))


def test_delete_removes_the_issue_its_own_rows_and_every_row_pointing_at_it_and_keeps_the_others(repo: DbIssueRepo, path: Path):
    repo.open(HOME.id, ISSUE, (LOW.id, FAR.id))
    repo.open(HOME.id, BARE, (LOW.id,))
    _write(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, ?)",
           [(ISSUE.id, LOW.id, "link"), (FAR.id, ISSUE.id, "explicit"), (LOW.id, BARE.id, "link")])
    _write(path, "INSERT INTO comments (id, entity_id, author, body, created_at) VALUES (?, ?, 'me', 'b', ?)",
           [("k1", ISSUE.id, STAMP), ("k2", BARE.id, STAMP)])
    _write(path, "INSERT INTO tags (entity_id, tag) VALUES (?, 'x')", [(ISSUE.id,), (BARE.id,)])
    repo.delete(ISSUE.id)
    assert _kept(path) == ([(BARE.id,)], [(BARE.id,)], [(LOW.id, BARE.id)], [(LOW.id, BARE.id)], [("k2",)], [(BARE.id,)])


@pytest.mark.parametrize("entity_id", [
    pytest.param(LOW.id, id="a card id"),
    pytest.param(UNKNOWN, id="an unknown id"),
    pytest.param(ISSUE.id[:8], id="a prefix of an issue's id"),
])
def test_delete_of_what_is_not_an_issue_removes_nothing(repo: DbIssueRepo, cards: DbCardRepo, path: Path, entity_id):
    repo.open(HOME.id, ISSUE, (LOW.id,))
    _write(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, ?)", [(ISSUE.id, LOW.id, "link")])
    before = _kept(path)
    repo.delete(entity_id)
    assert (_kept(path), cards.get(LOW.id)) == (before, LOW)


def test_a_deleted_issue_leaves_the_card_graph(repo: DbIssueRepo, cards: DbCardRepo):
    repo.open(HOME.id, ISSUE, (FAR.id,))
    repo.delete(ISSUE.id)
    graph = cards.graph()
    assert (ISSUE.id in graph, graph[FAR.id].blocked_by, repo.get(ISSUE.id)) == (False, (), None)


def test_a_card_deleted_leaves_the_issues_blocks(repo: DbIssueRepo, cards: DbCardRepo):
    repo.open(HOME.id, ISSUE, (LOW.id, HIGH.id))
    cards.delete([LOW.id])
    assert repo.blocks(ISSUE.id) == (BlockedCard(HIGH.id, "High"),)
