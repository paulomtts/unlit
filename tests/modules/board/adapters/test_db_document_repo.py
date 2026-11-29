import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.db_document_repo import DbDocumentRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, Document, Owner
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
STAMP = "2026-11-28T20:10:15.123456+00:00"
EARLY = "2026-01-01T00:00:00+00:00"
LATER = "2026-12-01T00:00:00+00:00"


def _doc(id: str, source_path: str, stem: str, created_at: str = STAMP) -> Document:
    return Document(id=id, title=f"Title of {stem}", source_path=source_path, stem=stem, content_hash="h", created_at=created_at,
                    updated_at=created_at)


NOTES = _doc("d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", "docs/notes.md", "notes")
B = _doc("d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2", "docs/b.md", "b")
A = _doc("d3d3d3d3-d3d3-4d3d-8d3d-d3d3d3d3d3d3", "docs/a.md", "a")
OLDEST = _doc("d4d4d4d4-d4d4-4d4d-8d4d-d4d4d4d4d4d4", "docs/z.md", "z", created_at=EARLY)
UMLAUT = _doc("d5d5d5d5-d5d5-4d5d-8d5d-d5d5d5d5d5d5", "docs/ä.md", "ä")
FAR = _doc("dadadada-dada-4ada-8ada-dadadadadada", "docs/notes.md", "notes")
SECOND = "d6d6d6d6-d6d6-4d6d-8d6d-d6d6d6d6d6d6"
CARD = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="Work", description=None, status="todo", parent_id=None,
            created_at=STAMP, updated_at=STAMP)
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"


def _linked(path: Path, client: SqliteClient, repo: DbDocumentRepo) -> None:
    repo.add(HOME.id, NOTES)
    DbCardRepo(client).add(HOME.id, CARD)
    _plain(path, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", CARD.id, NOTES.id)
    _plain(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')", CARD.id, NOTES.id)
    _plain(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'link')", NOTES.id, CARD.id)


def _left(path: Path) -> tuple[list[tuple], ...]:
    return (_plain(path, "SELECT id, kind FROM entities ORDER BY id"), _plain(path, "SELECT id FROM documents"),
            _plain(path, "SELECT card_id, blocks_on_id FROM blocked_by"), _plain(path, "SELECT src_id, dst_id FROM refs ORDER BY src_id"))


def _plain(path: Path, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        rows = connection.execute(sql, parameters).fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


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
def repo(client: SqliteClient) -> DbDocumentRepo:
    return DbDocumentRepo(client)


def test_add_writes_the_entity_of_its_project_and_the_document_row_seen_by_a_plain_connection(repo: DbDocumentRepo, path: Path):
    repo.add(HOME.id, NOTES)
    entity = _plain(path, "SELECT kind, project_id FROM entities WHERE id = ?", NOTES.id)
    row = _plain(path, "SELECT project_id, title, source_path, stem, content_hash, created_at, updated_at FROM documents WHERE id = ?",
                 NOTES.id)
    assert (entity, row) == ([("document", HOME.id)], [(HOME.id, "Title of notes", "docs/notes.md", "notes", "h", STAMP, STAMP)])


def test_in_project_answers_by_created_at_then_source_path_and_only_that_projects(repo: DbDocumentRepo):
    for project_id, document in ((HOME.id, B), (AWAY.id, FAR), (HOME.id, A), (HOME.id, OLDEST)):
        repo.add(project_id, document)
    assert (repo.in_project(HOME.id), repo.in_project(AWAY.id)) == ((OLDEST, A, B), (FAR,))


def test_in_project_of_a_project_with_none_is_empty(repo: DbDocumentRepo):
    assert repo.in_project(HOME.id) == ()


@pytest.mark.parametrize("project_id, source_path, found", [
    pytest.param(HOME.id, "docs/notes.md", NOTES, id="the project's own path"),
    pytest.param(AWAY.id, "docs/notes.md", FAR, id="the same path in another project is that project's"),
    pytest.param(HOME.id, "docs/NOTES.md", None, id="a path is matched exactly, case included"),
    pytest.param(HOME.id, "docs/notes", None, id="never by prefix"),
])
def test_at_path_reads_one_project_only(repo: DbDocumentRepo, project_id, source_path, found):
    repo.add(HOME.id, NOTES)
    repo.add(AWAY.id, FAR)
    assert repo.at_path(project_id, source_path) == found


@pytest.mark.parametrize("project_id, stem, found", [
    pytest.param(HOME.id, "notes", NOTES, id="the same stem"),
    pytest.param(HOME.id, "NOTES", NOTES, id="ascii case is folded, as NOCASE does"),
    pytest.param(AWAY.id, "Notes", FAR, id="another project's stem is that project's"),
    pytest.param(HOME.id, "ä", UMLAUT, id="a non-ascii stem as it is"),
    pytest.param(HOME.id, "Ä", None, id="non-ascii case is not folded"),
    pytest.param(HOME.id, "note", None, id="never by prefix"),
])
def test_named_matches_the_stem_without_regard_to_ascii_case_in_one_project(repo: DbDocumentRepo, project_id, stem, found):
    repo.add(HOME.id, NOTES)
    repo.add(HOME.id, UMLAUT)
    repo.add(AWAY.id, FAR)
    assert repo.named(project_id, stem) == found


@pytest.mark.parametrize("second", [
    pytest.param(_doc(SECOND, "docs/notes.md", "other"), id="the same path (brd test_project_scope.py:84)"),
    pytest.param(_doc(SECOND, "other/Notes.md", "Notes"), id="a stem equal under NOCASE"),
])
def test_a_second_document_with_the_same_path_or_stem_raises_and_stores_nothing(repo: DbDocumentRepo, path: Path, second):
    repo.add(HOME.id, NOTES)
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(HOME.id, second)
    assert (_plain(path, "SELECT id FROM entities WHERE kind = 'document'"), repo.in_project(HOME.id)) == ([(NOTES.id,)], (NOTES,))


def test_the_same_path_and_stem_in_another_project_are_stored(repo: DbDocumentRepo):
    repo.add(HOME.id, NOTES)
    repo.add(AWAY.id, FAR)
    assert (repo.in_project(HOME.id), repo.in_project(AWAY.id)) == ((NOTES,), (FAR,))


def test_revise_stores_the_hash_and_updated_at_of_that_document_only(repo: DbDocumentRepo):
    repo.add(HOME.id, NOTES)
    repo.add(HOME.id, A)
    repo.revise(NOTES.id, "n", LATER)
    assert repo.in_project(HOME.id) == (A, replace(NOTES, content_hash="n", updated_at=LATER))


def test_the_card_graph_and_owner_see_an_added_document(repo: DbDocumentRepo, client: SqliteClient):
    repo.add(HOME.id, NOTES)
    cards = DbCardRepo(client)
    assert (cards.graph()[NOTES.id], cards.owner(NOTES.id)) == (
        Node(kind="document", title="Title of notes", owner=HOME, status=None), HOME)


@pytest.mark.parametrize("document_id, found", [
    pytest.param(NOTES.id, NOTES, id="a document of this project, every field (brd test_documents.py:273)"),
    pytest.param(FAR.id, FAR, id="a document of another project"),
    pytest.param(CARD.id, None, id="a card id is no document"),
    pytest.param(NOTES.id[:8], None, id="never by prefix"),
])
def test_get_answers_exactly_that_document_of_any_project(repo: DbDocumentRepo, client: SqliteClient, document_id, found):
    repo.add(HOME.id, NOTES)
    repo.add(AWAY.id, FAR)
    DbCardRepo(client).add(HOME.id, CARD)
    assert repo.get(document_id) == found


def test_delete_removes_the_document_its_entity_and_every_row_pointing_at_it(repo: DbDocumentRepo, client: SqliteClient, path: Path):
    _linked(path, client, repo)
    repo.delete(NOTES.id)
    assert (repo.get(NOTES.id), _left(path)) == (None, ([(CARD.id, "card")], [], [], []))


@pytest.mark.parametrize("target", [
    pytest.param(UNKNOWN, id="an unknown id"),
    pytest.param(CARD.id, id="a card id"),
])
def test_delete_of_what_is_no_document_changes_nothing(repo: DbDocumentRepo, client: SqliteClient, path: Path, target):
    _linked(path, client, repo)
    before = _left(path)
    repo.delete(target)
    assert _left(path) == before


def test_amend_stores_title_path_stem_and_updated_at_and_keeps_hash_and_created_at(repo: DbDocumentRepo, client: SqliteClient):
    repo.add(HOME.id, NOTES)
    repo.add(HOME.id, A)
    repo.amend(replace(NOTES, title="Moved", source_path="other/moved.md", stem="moved", content_hash="ignored", created_at=EARLY,
                       updated_at=LATER))
    kept = replace(NOTES, title="Moved", source_path="other/moved.md", stem="moved", updated_at=LATER)
    cards = DbCardRepo(client)
    assert (repo.get(NOTES.id), repo.in_project(HOME.id), cards.graph()[NOTES.id], cards.owner(NOTES.id)) == (
        kept, (A, kept), Node(kind="document", title="Moved", owner=HOME, status=None), HOME)


@pytest.mark.parametrize("amended", [
    pytest.param(replace(NOTES, source_path="docs/a.md", stem="other"), id="another document's path"),
    pytest.param(replace(NOTES, source_path="other/A.md", stem="A"), id="another document's stem under NOCASE"),
])
def test_amend_onto_another_documents_path_or_stem_raises_and_keeps_the_row(repo: DbDocumentRepo, amended):
    repo.add(HOME.id, NOTES)
    repo.add(HOME.id, A)
    with pytest.raises(sqlite3.IntegrityError):
        repo.amend(amended)
    assert repo.get(NOTES.id) == NOTES


@pytest.mark.parametrize("amended", [
    pytest.param(replace(A, source_path="docs/notes.md", stem="notes"), id="another project's path and stem"),
    pytest.param(replace(A, source_path="docs/A.md", stem="A"), id="its own stem in another case"),
])
def test_amend_to_a_path_or_stem_no_other_document_of_its_project_holds_is_stored(repo: DbDocumentRepo, amended):
    repo.add(AWAY.id, FAR)
    repo.add(HOME.id, A)
    repo.amend(amended)
    assert (repo.get(A.id), repo.get(FAR.id)) == (amended, FAR)
