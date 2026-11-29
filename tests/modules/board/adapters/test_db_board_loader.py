import sqlite3
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_board_loader import DbBoardLoader
from unlit.modules.board.domain.errors import SnapshotInconsistent
from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry
from unlit.modules.board.domain.published import Card, Comment, Document, EntityTag, Issue, ProjectRecord, StoredRef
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

OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
SOURCE = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=OLD)
HOME = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
M1 = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
M2 = "e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
PARENT = Card(C1, "Parent", "see [[notes]]", "todo", None, OLD, LATER)
CHILD = Card(C2, "Child", None, "done", C1, OLD, LATER)
ISSUE = Issue(I1, "Bug", "b", "closed", "wontfix", OLD, LATER)
DOCUMENT = Document(D1, "Notes", "docs/notes.md", "notes", "abc", OLD, LATER)
TABLES = ("projects", "entities", "cards", "issues", "documents", "blocked_by", "comments", "tags", "refs")


def _entry(project: ProjectRecord = SOURCE, cards=(), issues=(), documents=(), comments=(), tags=(), refs=()) -> IncomingEntry:
    return IncomingEntry(project, tuple(cards), tuple(issues), tuple(documents), tuple(comments), tuple(tags), tuple(refs))


FULL = _entry(cards=(IncomingCard(PARENT, (GHOST,)), IncomingCard(CHILD, (I1, C1))), issues=(ISSUE,),
              documents=(IncomingDocument(DOCUMENT, "# Notes\n"),),
              comments=(Comment(M2, C1, "claude", "late", LATER), Comment(M1, I1, "bob", "early", OLD)),
              tags=(EntityTag(D1, "design"), EntityTag(C1, "#Odd")),
              refs=(StoredRef(I1, D1, "explicit"), StoredRef(C1, GHOST, "explicit")))


def _rows(path: Path, sql: str) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def _counts(path: Path) -> list[int]:
    return [_rows(path, f"SELECT COUNT(*) FROM {table}")[0][0] for table in TABLES]


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "unlit.db"


@pytest.fixture
def client(path: Path) -> SqliteClient:
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *BLOCKED_BY, *REFS, *COMMENTS,
                                               *TAGS)),))
    with client.connect():
        pass
    return client


@pytest.fixture
def home(path: Path, client: SqliteClient) -> ProjectRecord:
    connection = sqlite3.connect(path)
    try:
        connection.execute("INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, ?)",
                           (HOME.id, HOME.name, HOME.root_path, HOME.created_at))
        connection.commit()
    finally:
        connection.close()
    return HOME


def test_with_register_the_project_row_holds_the_four_recorded_fields(path: Path, client: SqliteClient):
    DbBoardLoader(client).load(SOURCE, True, _entry())
    assert _rows(path, "SELECT id, name, root_path, created_at FROM projects") == [(SOURCE.id, "source", "/r/source", OLD)]


def test_without_register_no_project_row_is_written_and_the_entities_are_the_targets(path: Path, client: SqliteClient, home):
    DbBoardLoader(client).load(home, False, _entry(project=SOURCE, cards=(IncomingCard(PARENT, ()),)))
    assert (_rows(path, "SELECT id FROM projects"), _rows(path, "SELECT id, kind, project_id FROM entities")) == (
        [(HOME.id,)], [(C1, "card", HOME.id)])


def test_every_row_and_field_is_stored_as_the_entry_holds_it_in_its_order(path: Path, client: SqliteClient):
    DbBoardLoader(client).load(SOURCE, True, FULL)
    assert _rows(path, "SELECT id, kind, project_id FROM entities ORDER BY rowid") == [
        (C1, "card", SOURCE.id), (C2, "card", SOURCE.id), (I1, "issue", SOURCE.id), (D1, "document", SOURCE.id)]
    assert _rows(path, "SELECT id, title, description, status, parent_id, created_at, updated_at FROM cards ORDER BY rowid") == [
        (C1, "Parent", "see [[notes]]", "todo", None, OLD, LATER), (C2, "Child", None, "done", C1, OLD, LATER)]
    assert _rows(path, "SELECT id, title, body, status, close_reason, created_at, updated_at FROM issues") == [
        (I1, "Bug", "b", "closed", "wontfix", OLD, LATER)]
    assert _rows(path, "SELECT id, project_id, title, source_path, stem, content_hash, created_at, updated_at FROM documents") == [
        (D1, SOURCE.id, "Notes", "docs/notes.md", "notes", "abc", OLD, LATER)]
    assert _rows(path, "SELECT card_id, blocks_on_id FROM blocked_by ORDER BY rowid") == [(C1, GHOST), (C2, I1), (C2, C1)]
    assert _rows(path, "SELECT id, entity_id, author, body, created_at FROM comments ORDER BY rowid") == [
        (M2, C1, "claude", "late", LATER), (M1, I1, "bob", "early", OLD)]
    assert _rows(path, "SELECT entity_id, tag FROM tags ORDER BY rowid") == [(D1, "design"), (C1, "#Odd")]
    assert _rows(path, "SELECT src_id, dst_id, origin FROM refs ORDER BY rowid") == [(I1, D1, "explicit"), (C1, GHOST, "explicit")]


@pytest.mark.parametrize("entry, reason", [
    pytest.param(_entry(cards=(IncomingCard(PARENT, ()),), documents=(IncomingDocument(DOCUMENT, "# Notes\n"),),
                        comments=(Comment(M1, "does-not-exist", "bob", "b", OLD),)),
                 "FOREIGN KEY constraint failed", id="a comment on no entity (brd test_snapshot.py:158)"),
    pytest.param(_entry(cards=(IncomingCard(Card(C1, "t", None, "bogus", None, OLD, OLD), ()),)), "CHECK constraint failed",
                 id="a card status out of range"),
    pytest.param(_entry(cards=(IncomingCard(PARENT, ()),), tags=(EntityTag(C1, "x"), EntityTag(C1, "x"))),
                 "UNIQUE constraint failed: tags.entity_id, tags.tag", id="a tag given twice"),
    pytest.param(_entry(cards=(IncomingCard(PARENT, (GHOST, GHOST)),)),
                 "UNIQUE constraint failed: blocked_by.card_id, blocked_by.blocks_on_id", id="a blocker given twice"),
])
def test_a_failed_load_leaves_no_row_in_any_table(path: Path, client: SqliteClient, entry, reason):
    with pytest.raises(SnapshotInconsistent) as raised:
        DbBoardLoader(client).load(SOURCE, True, entry)
    assert (raised.value.reason.startswith(reason), _counts(path)) == (True, [0] * len(TABLES))
