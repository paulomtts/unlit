import os
import sqlite3
import threading
from dataclasses import replace
from pathlib import Path

import pytest

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.infra.sql.tables.blocked_by import BLOCKED_BY
from unlit.infra.sql.tables.cards import CARDS
from unlit.infra.sql.tables.comments import COMMENTS
from unlit.infra.sql.tables.documents import DOCUMENTS
from unlit.infra.sql.tables.entities import ENTITIES
from unlit.infra.sql.tables.issues import ISSUES
from unlit.infra.sql.tables.projects import PROJECTS
from unlit.infra.sql.tables.refs import REFS
from unlit.infra.sql.tables.tags import TAGS
from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, Owner

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
ISSUE_ID = "99999999-9999-4999-8999-999999999999"
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
CARD = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="My card", description="the details", status="todo",
            parent_id=None, created_at="2026-11-28T20:10:15.123456+00:00", updated_at="2026-11-28T20:10:15.123456+00:00")
BARE = Card(id="d1d1d1d1-d1d1-4d1d-8d1d-d1d1d1d1d1d1", title="", description=None, status="todo", parent_id=None,
            created_at="2026-11-28T20:10:16+00:00", updated_at="2026-11-28T20:10:16+00:00")


def _card(id: str, parent_id: str | None = None, created_at: str = "2026-11-28T20:10:15+00:00") -> Card:
    return Card(id=id, title="t", description=None, status="todo", parent_id=parent_id, created_at=created_at,
                updated_at=created_at)


def _plain(path: Path, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql, parameters).fetchall()
    finally:
        connection.close()


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "unlit.db"


@pytest.fixture
def repo(path: Path) -> DbCardRepo:
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *BLOCKED_BY, *REFS, *COMMENTS,
                                               *TAGS)),))
    with client.connect() as connection:
        connection.executemany(
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, '2026-01-02T03:04:05+00:00')",
            [(HOME.id, HOME.name, "/r/home"), (AWAY.id, AWAY.name, "/r/away")],
        )
        connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", (ISSUE_ID, AWAY.id))
        connection.execute(
            "INSERT INTO issues (id, title, status, created_at, updated_at) "
            "VALUES (?, 'an issue', 'open', '2026-01-02T03:04:05+00:00', '2026-01-02T03:04:05+00:00')",
            (ISSUE_ID,),
        )
        connection.commit()
    return DbCardRepo(client)


def test_an_added_card_is_read_back_as_it_was_given(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    assert repo.get(CARD.id) == CARD


def test_a_card_without_a_description_or_a_parent_reads_them_back_as_none(repo: DbCardRepo):
    repo.add(HOME.id, BARE)
    assert repo.get(BARE.id) == BARE


@pytest.mark.parametrize("card_id", [
    pytest.param(UNKNOWN, id="an unknown id"),
    pytest.param(ISSUE_ID, id="the id of an issue"),
    pytest.param(CARD.id[:8], id="a prefix of a card's id"),
    pytest.param(CARD.id.upper(), id="a card's id in capitals"),
])
def test_get_answers_none_for_what_is_not_a_card(repo: DbCardRepo, card_id):
    repo.add(HOME.id, CARD)
    assert repo.get(card_id) is None


def test_an_added_card_is_seen_by_a_plain_connection_as_an_entity_of_its_project(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, CARD)
    entity = _plain(path, "SELECT kind, project_id FROM entities WHERE id = ?", CARD.id)
    card = _plain(path, "SELECT title, description, status, parent_id, created_at, updated_at FROM cards WHERE id = ?", CARD.id)
    assert (entity, card) == ([("card", HOME.id)], [("My card", "the details", "todo", None, CARD.created_at, CARD.updated_at)])


@pytest.mark.parametrize("entity_id, owner", [
    pytest.param(CARD.id, HOME, id="a card is owned by the project it was added to"),
    pytest.param(ISSUE_ID, AWAY, id="an issue is owned by its project"),
    pytest.param(UNKNOWN, None, id="an unknown id has no owner"),
])
def test_owner(repo: DbCardRepo, entity_id, owner):
    repo.add(HOME.id, CARD)
    assert repo.owner(entity_id) == owner


def test_the_schema_still_refuses_a_parent_of_another_project_and_nothing_is_kept(repo: DbCardRepo, path: Path):
    repo.add(AWAY.id, CARD)
    child = _card("e1e1e1e1-e1e1-4e1e-8e1e-e1e1e1e1e1e1", parent_id=CARD.id)
    with pytest.raises(sqlite3.IntegrityError, match="same project"):
        repo.add(HOME.id, child)
    entities = _plain(path, "SELECT id FROM entities WHERE id = ?", child.id)
    cards = _plain(path, "SELECT id FROM cards WHERE id = ?", child.id)
    assert (entities, cards) == ([], [])


def test_a_failed_add_leaves_no_lock_behind(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(HOME.id, CARD)
    repo.add(HOME.id, BARE)
    assert repo.get(BARE.id) == BARE


def test_children_come_back_oldest_first_and_a_grandchild_is_not_a_child(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    middle = _card("f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2", CARD.id, "2026-11-28T20:10:17+00:00")
    newest = _card("f3f3f3f3-f3f3-4f3f-8f3f-f3f3f3f3f3f3", CARD.id, "2026-11-28T20:10:18+00:00")
    oldest = _card("f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1", CARD.id, "2026-11-28T20:10:16+00:00")
    for child in (middle, newest, oldest):
        repo.add(HOME.id, child)
    repo.add(HOME.id, _card("f4f4f4f4-f4f4-4f4f-8f4f-f4f4f4f4f4f4", oldest.id, "2026-11-28T20:10:19+00:00"))
    assert repo.children(CARD.id) == (oldest.id, middle.id, newest.id)


def test_a_card_with_no_children_has_none(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    assert repo.children(CARD.id) == ()


def test_children_sharing_a_created_at_come_back_by_id(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    for child_id in ("f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2", "f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1"):
        repo.add(HOME.id, _card(child_id, CARD.id, "2026-11-28T20:10:17+00:00"))
    assert repo.children(CARD.id) == ("f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1", "f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2")


def test_children_in_maps_each_parent_of_the_project_to_its_children_oldest_first_then_by_id(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    tied_high = _card("f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2", CARD.id, "2026-11-28T20:10:17+00:00")
    tied_low = _card("f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1", CARD.id, "2026-11-28T20:10:17+00:00")
    oldest = _card("f3f3f3f3-f3f3-4f3f-8f3f-f3f3f3f3f3f3", CARD.id, "2026-11-28T20:10:16+00:00")
    grandchild = _card("f4f4f4f4-f4f4-4f4f-8f4f-f4f4f4f4f4f4", oldest.id, "2026-11-28T20:10:19+00:00")
    for card in (tied_high, tied_low, oldest, grandchild):
        repo.add(HOME.id, card)
    far = _card("e1e1e1e1-e1e1-4e1e-8e1e-e1e1e1e1e1e1")
    repo.add(AWAY.id, far)
    repo.add(AWAY.id, _card("e2e2e2e2-e2e2-4e2e-8e2e-e2e2e2e2e2e2", far.id))
    assert (repo.children_in(HOME.id), repo.children_in(AWAY.id)) == (
        {CARD.id: (oldest.id, tied_low.id, tied_high.id), oldest.id: (grandchild.id,)},
        {far.id: ("e2e2e2e2-e2e2-4e2e-8e2e-e2e2e2e2e2e2",)},
    )


def test_children_in_of_a_project_without_children_is_empty(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    assert (repo.children_in(HOME.id), repo.children_in(AWAY.id)) == ({}, {})


PARENT = _card("a1a1a1a1-a1a1-4a1a-8a1a-a1a1a1a1a1a1", None, "2026-11-28T20:10:10+00:00")
LATE_CHILD = _card("a3a3a3a3-a3a3-4a3a-8a3a-a3a3a3a3a3a3", PARENT.id, "2026-11-28T20:10:13+00:00")
EARLY_CHILD = replace(_card("a2a2a2a2-a2a2-4a2a-8a2a-a2a2a2a2a2a2", PARENT.id, "2026-11-28T20:10:12+00:00"), status="done")
LONE_DONE = replace(_card("a4a4a4a4-a4a4-4a4a-8a4a-a4a4a4a4a4a4", None, "2026-11-28T20:10:11+00:00"), status="done")
FAR = _card("b1b1b1b1-b1b1-4b1b-8b1b-b1b1b1b1b1b1", None, "2026-11-28T20:10:09+00:00")


@pytest.mark.parametrize("status, parent_id, then", [
    pytest.param(None, None, (PARENT, LONE_DONE, EARLY_CHILD, LATE_CHILD),
                 id="no filter: every card of the project, oldest first (brd test_db.py:595, :647)"),
    pytest.param("done", None, (LONE_DONE, EARLY_CHILD), id="by stored status (brd test_db.py:602)"),
    pytest.param(None, PARENT.id, (EARLY_CHILD, LATE_CHILD), id="by parent (brd test_db.py:609)"),
    pytest.param("done", PARENT.id, (EARLY_CHILD,), id="both filters"),
    pytest.param(None, FAR.id, (), id="a parent of another project answers nothing (brd test_project_scope.py:432)"),
    pytest.param("blocked", None, (), id="a status no card can have"),
    pytest.param(None, "", (), id="an empty parent id"),
    pytest.param("todo' OR '1'='1", None, (), id="a filter value is bound, never read as SQL"),
])
def test_in_project(repo: DbCardRepo, status, parent_id, then):
    repo.add(AWAY.id, FAR)
    for card in (PARENT, LATE_CHILD, LONE_DONE, EARLY_CHILD):
        repo.add(HOME.id, card)
    assert repo.in_project(HOME.id, status, parent_id) == then


def test_a_project_with_no_cards_lists_none(repo: DbCardRepo):
    repo.add(AWAY.id, FAR)
    assert repo.in_project(HOME.id, None, None) == ()


def test_parents_maps_each_card_of_the_project_to_its_parent(repo: DbCardRepo):
    repo.add(AWAY.id, FAR)
    for card in (PARENT, LATE_CHILD, LONE_DONE):
        repo.add(HOME.id, card)
    assert repo.parents(HOME.id) == {PARENT.id: None, LATE_CHILD.id: PARENT.id, LONE_DONE.id: None}


def test_parents_of_a_project_with_no_cards_is_empty(repo: DbCardRepo):
    repo.add(AWAY.id, FAR)
    assert repo.parents(HOME.id) == {}


@pytest.mark.parametrize("changes, then", [
    pytest.param({"title": "New", "updated_at": "2026-11-29T00:00:00+00:00"},
                 replace(LATE_CHILD, title="New", updated_at="2026-11-29T00:00:00+00:00"),
                 id="only the given columns change (brd test_db.py:586)"),
    pytest.param({"parent_id": None}, replace(LATE_CHILD, parent_id=None), id="a parent of none clears it"),
    pytest.param({"description": ""}, replace(LATE_CHILD, description=""), id="an empty description is stored as given"),
    pytest.param({"status": "archived", "parent_id": LONE_DONE.id}, replace(LATE_CHILD, status="archived", parent_id=LONE_DONE.id),
                 id="several columns in one write"),
])
def test_update_writes_exactly_the_given_columns(repo: DbCardRepo, changes, then):
    for card in (PARENT, LATE_CHILD, LONE_DONE):
        repo.add(HOME.id, card)
    repo.update(LATE_CHILD.id, changes)
    assert (repo.get(LATE_CHILD.id), repo.get(PARENT.id), repo.get(LONE_DONE.id)) == (then, PARENT, LONE_DONE)


def test_an_update_is_seen_by_a_plain_connection(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, CARD)
    repo.update(CARD.id, {"title": "Seen", "updated_at": "2026-11-29T00:00:00+00:00"})
    assert _plain(path, "SELECT title, updated_at FROM cards WHERE id = ?", CARD.id) == [("Seen", "2026-11-29T00:00:00+00:00")]


@pytest.mark.parametrize("changes, error, match", [
    pytest.param({"parent_id": FAR.id}, sqlite3.IntegrityError, "same project",
                 id="the trigger refuses a parent of another project (brd test_db.py:856)"),
    pytest.param({"status": "blocked"}, sqlite3.IntegrityError, "CHECK", id="the CHECK refuses a status that is not stored"),
    pytest.param({"id": UNKNOWN}, ValueError, "id", id="a key outside the writable columns is never written"),
])
def test_a_refused_update_changes_nothing(repo: DbCardRepo, changes, error, match):
    repo.add(AWAY.id, FAR)
    repo.add(HOME.id, CARD)
    with pytest.raises(error, match=match):
        repo.update(CARD.id, changes)
    assert (repo.get(CARD.id), repo.get(UNKNOWN)) == (CARD, None)


def test_a_failed_update_leaves_no_lock_behind(repo: DbCardRepo):
    repo.add(AWAY.id, FAR)
    repo.add(HOME.id, CARD)
    with pytest.raises(sqlite3.IntegrityError):
        repo.update(CARD.id, {"parent_id": FAR.id})
    repo.add(HOME.id, BARE)
    assert repo.get(BARE.id) == BARE


ONE = _card("01010101-0101-4101-8101-010101010101", None, "2026-11-28T20:10:01+00:00")
TWO = _card("02020202-0202-4202-8202-020202020202", None, "2026-11-28T20:10:02+00:00")
THREE = _card("03030303-0303-4303-8303-030303030303", None, "2026-11-28T20:10:03+00:00")
UNDER_ONE = _card("04040404-0404-4404-8404-040404040404", ONE.id, "2026-11-28T20:10:04+00:00")


def _write(path: Path, sql: str, rows: list[tuple]) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.executemany(sql, rows)
        connection.commit()
    finally:
        connection.close()


def _blocked(path: Path, *rows: tuple[str, str]) -> None:
    _write(path, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", list(rows))


def _refs(path: Path, *rows: tuple[str, str, str]) -> None:
    _write(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, ?)", list(rows))


def _edges(path: Path) -> tuple[list[tuple], list[tuple]]:
    return (_plain(path, "SELECT card_id, blocks_on_id FROM blocked_by ORDER BY card_id, blocks_on_id"),
            _plain(path, "SELECT src_id, dst_id, origin FROM refs ORDER BY src_id, dst_id, origin"))


def test_a_deleted_card_is_gone_for_a_plain_connection(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    repo.delete([ONE.id])
    entities = _plain(path, "SELECT id FROM entities WHERE kind = 'card'")
    cards = _plain(path, "SELECT id FROM cards")
    assert (repo.get(ONE.id), entities, cards) == (None, [(TWO.id,)], [(TWO.id,)])


def test_delete_removes_the_cards_edges_in_both_directions(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (THREE.id, ONE.id), (ONE.id, TWO.id))
    repo.delete([ONE.id])
    assert (_edges(path), repo.get(TWO.id), repo.get(THREE.id)) == (([], []), TWO, THREE)


def test_delete_removes_every_edge_pointing_at_the_card_and_keeps_the_others(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (THREE.id, ONE.id), (THREE.id, TWO.id))
    _refs(path, (TWO.id, ONE.id, "explicit"), (THREE.id, ONE.id, "link"))
    repo.delete([ONE.id])
    assert _edges(path) == ([(THREE.id, TWO.id)], [])


def test_delete_removes_edges_from_a_card_of_another_project(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(AWAY.id, TWO)
    _blocked(path, (TWO.id, ONE.id))
    _refs(path, (TWO.id, ONE.id, "explicit"))
    repo.delete([ONE.id])
    assert (_edges(path), repo.get(TWO.id)) == (([], []), TWO)


def test_delete_removes_edges_from_an_issue_and_keeps_the_issue(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    _blocked(path, (ISSUE_ID, ONE.id))
    _refs(path, (ISSUE_ID, ONE.id, "link"))
    repo.delete([ONE.id])
    assert (_edges(path), _plain(path, "SELECT kind FROM entities WHERE id = ?", ISSUE_ID)) == (([], []), [("issue",)])


def test_delete_removes_the_cards_own_comments_tags_and_refs_and_keeps_another_cards(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    _write(path, "INSERT INTO comments (id, entity_id, author, body, created_at) VALUES (?, ?, 'me', 'b', '2026-01-01T00:00:00+00:00')",
           [("k1", ONE.id), ("k2", TWO.id)])
    _write(path, "INSERT INTO tags (entity_id, tag) VALUES (?, 'x')", [(ONE.id,), (TWO.id,)])
    _refs(path, (ONE.id, TWO.id, "explicit"), (TWO.id, ISSUE_ID, "link"))
    repo.delete([ONE.id])
    kept = (_plain(path, "SELECT id FROM comments"), _plain(path, "SELECT entity_id FROM tags"), _edges(path)[1])
    assert kept == ([("k2",)], [(TWO.id,)], [(TWO.id, ISSUE_ID, "link")])


def test_delete_of_a_child_then_its_parent_removes_both(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, UNDER_ONE)
    repo.delete([UNDER_ONE.id, ONE.id])
    cards = _plain(path, "SELECT id FROM entities WHERE kind = 'card'")
    assert (repo.get(ONE.id), repo.get(UNDER_ONE.id), cards) == (None, None, [])


def test_a_refused_delete_removes_nothing_at_all(repo: DbCardRepo, path: Path):
    for card in (ONE, UNDER_ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (THREE.id, ONE.id), (THREE.id, TWO.id))
    _refs(path, (THREE.id, UNDER_ONE.id, "explicit"))
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.delete([TWO.id, ONE.id, UNDER_ONE.id])
    kept = (repo.get(TWO.id), repo.get(ONE.id), repo.get(UNDER_ONE.id))
    assert (kept, _edges(path)) == ((TWO, ONE, UNDER_ONE), ([(THREE.id, ONE.id), (THREE.id, TWO.id)],
                                                            [(THREE.id, UNDER_ONE.id, "explicit")]))


def test_a_failed_delete_leaves_no_lock_behind(repo: DbCardRepo):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, UNDER_ONE)
    with pytest.raises(sqlite3.IntegrityError):
        repo.delete([ONE.id])
    repo.add(HOME.id, BARE)
    assert repo.get(BARE.id) == BARE


def test_delete_skips_an_issue_id_and_the_edges_pointing_at_it(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    _blocked(path, (ONE.id, ISSUE_ID))
    _refs(path, (ONE.id, ISSUE_ID, "link"))
    repo.delete([ISSUE_ID])
    issue = _plain(path, "SELECT kind FROM entities WHERE id = ?", ISSUE_ID)
    assert (issue, _edges(path)) == ([("issue",)], ([(ONE.id, ISSUE_ID)], [(ONE.id, ISSUE_ID, "link")]))


def test_delete_skips_an_unknown_id(repo: DbCardRepo):
    repo.add(HOME.id, ONE)
    repo.delete([UNKNOWN])
    assert repo.get(ONE.id) == ONE


CLOSED_ID = "98989898-9898-4989-8989-989898989898"
DOC_ID = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
LOW = "0a0a0a0a-0a0a-4a0a-8a0a-0a0a0a0a0a0a"
HIGH = "f9f9f9f9-f9f9-4f9f-8f9f-f9f9f9f9f9f9"


def test_graph_holds_every_entity_of_every_project_with_its_kind_title_owner_and_status(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, UNDER_ONE)
    repo.add(AWAY.id, replace(TWO, title="Far", status="done"))
    _write(path, "INSERT INTO entities (id, kind, project_id) VALUES (?, ?, ?)",
           [(CLOSED_ID, "issue", HOME.id), (DOC_ID, "document", AWAY.id)])
    _write(path, "INSERT INTO issues (id, title, status, created_at, updated_at) VALUES (?, 'shut', 'closed', 't', 't')",
           [(CLOSED_ID,)])
    _write(path, "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                 "VALUES (?, ?, 'Notes', 'notes.md', 'notes', 'h', 't', 't')", [(DOC_ID, AWAY.id)])
    assert repo.graph() == {
        ONE.id: Node(kind="card", title="t", owner=HOME, status="todo"),
        UNDER_ONE.id: Node(kind="card", title="t", owner=HOME, status="todo", parent_id=ONE.id),
        TWO.id: Node(kind="card", title="Far", owner=AWAY, status="done"),
        ISSUE_ID: Node(kind="issue", title="an issue", owner=AWAY, status="open"),
        CLOSED_ID: Node(kind="issue", title="shut", owner=HOME, status="closed"),
        DOC_ID: Node(kind="document", title="Notes", owner=AWAY, status=None),
    }


def test_blocked_by_reads_back_ascending_whatever_the_insertion_order_and_keeps_a_dangling_target(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (ONE.id, HIGH), (ONE.id, THREE.id), (ONE.id, LOW), (ONE.id, TWO.id))
    graph = repo.graph()
    assert (graph[ONE.id].blocked_by, graph[TWO.id].blocked_by, HIGH in graph, LOW in graph) == (
        (TWO.id, THREE.id, LOW, HIGH), (), False, False)


def test_graph_of_an_empty_store_holds_only_the_seeded_issue(repo: DbCardRepo):
    assert list(repo.graph()) == [ISSUE_ID]


def test_add_stores_an_edge_to_each_blocker_and_graph_reads_them_ascending(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    repo.add(HOME.id, THREE, (TWO.id, ONE.id))
    assert (_edges(path)[0], repo.graph()[THREE.id].blocked_by) == ([(THREE.id, ONE.id), (THREE.id, TWO.id)], (ONE.id, TWO.id))


def test_add_with_a_blocker_given_twice_raises_and_stores_neither_the_card_nor_an_edge(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(HOME.id, TWO, (ONE.id, ONE.id))
    assert (repo.get(TWO.id), _plain(path, "SELECT id FROM entities WHERE id = ?", TWO.id), _edges(path)[0]) == (None, [], [])


def test_add_without_blockers_stores_no_edge(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    assert (repo.get(ONE.id), _edges(path)[0]) == (ONE, [])


def test_block_stores_the_edge_for_a_plain_connection_and_leaves_the_card_as_it_was(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    repo.block(ONE.id, TWO.id)
    assert (_edges(path)[0], repo.get(ONE.id)) == ([(ONE.id, TWO.id)], ONE)


def test_a_repeated_block_raises_and_keeps_one_edge(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    repo.block(ONE.id, TWO.id)
    with pytest.raises(sqlite3.IntegrityError):
        repo.block(ONE.id, TWO.id)
    assert _edges(path)[0] == [(ONE.id, TWO.id)]


def test_a_failed_block_leaves_no_lock_behind(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    repo.block(ONE.id, TWO.id)
    with pytest.raises(sqlite3.IntegrityError):
        repo.block(ONE.id, TWO.id)
    repo.block(ONE.id, THREE.id)
    assert _edges(path)[0] == [(ONE.id, TWO.id), (ONE.id, THREE.id)]


def test_unblock_removes_only_that_edge(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (ONE.id, TWO.id), (ONE.id, THREE.id), (TWO.id, THREE.id))
    repo.unblock(ONE.id, TWO.id)
    assert _edges(path)[0] == [(ONE.id, THREE.id), (TWO.id, THREE.id)]


def test_unblock_of_an_edge_not_stored_changes_nothing(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    _blocked(path, (ONE.id, TWO.id))
    repo.unblock(ONE.id, UNKNOWN)
    assert _edges(path)[0] == [(ONE.id, TWO.id)]


def test_a_forked_child_reads_the_graph_after_its_parent_exited(tmp_path: Path) -> None:
    client = SqliteClient(tmp_path / "own.db", (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *BLOCKED_BY)),))
    repo = DbCardRepo(client)
    verdict_read, verdict_write = os.pipe()
    parent_gone_read, parent_gone_write = os.pipe()

    def child() -> int:
        try:
            os.close(parent_gone_write)
            os.read(parent_gone_read, 1)
            writer = threading.Thread(target=lambda: repo.add(HOME.id, CARD))
            writer.start()
            writer.join()
            repo.graph()
        except BaseException:
            return 1
        return 0

    def parent() -> int:
        with client.connect() as connection:
            connection.execute(
                "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, '2026-01-02T03:04:05+00:00')",
                (HOME.id, HOME.name, "/r/home"),
            )
            connection.commit()
        repo.graph()
        if os.fork() == 0:
            code = child()
            os.write(verdict_write, str(code).encode())
            os._exit(0)
        client.close()
        return 0

    pid = os.fork()
    if pid == 0:
        os._exit(parent())
    os.waitpid(pid, 0)
    os.close(parent_gone_write)
    os.close(verdict_write)
    assert os.read(verdict_read, 1) == b"0"
