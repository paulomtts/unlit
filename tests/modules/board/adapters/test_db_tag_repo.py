import sqlite3
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_document_repo import DbDocumentRepo
from unlit.modules.board.adapters.db_tag_repo import DbTagRepo
from unlit.modules.board.domain.published import Document, EntityTag, Owner, TagCount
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
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"


def _doc(id: str, stem: str) -> Document:
    return Document(id=id, title=stem, source_path=f"docs/{stem}.md", stem=stem, content_hash="h", created_at=STAMP,
                    updated_at=STAMP)


NOTES = _doc("d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", "notes")
B = _doc("d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2", "b")
FAR = _doc("dadadada-dada-4ada-8ada-dadadadadada", "far")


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
    documents = DbDocumentRepo(client)
    documents.add(HOME.id, NOTES)
    documents.add(HOME.id, B)
    documents.add(AWAY.id, FAR)
    return client


@pytest.fixture
def repo(client: SqliteClient) -> DbTagRepo:
    return DbTagRepo(client)


def test_add_stores_each_pair_once_and_on_answers_them_ascending(repo: DbTagRepo, path: Path):
    repo.add(NOTES.id, ("b", "a", "b"))
    repo.add(NOTES.id, ("a", "c"))
    rows = _plain(path, "SELECT entity_id, tag FROM tags ORDER BY tag")
    assert (repo.on(NOTES.id), rows) == (("a", "b", "c"), [(NOTES.id, "a"), (NOTES.id, "b"), (NOTES.id, "c")])


def test_on_an_entity_without_tags_or_unknown_is_empty(repo: DbTagRepo):
    repo.add(B.id, ("x",))
    assert (repo.on(NOTES.id), repo.on(UNKNOWN)) == ((), ())


def test_remove_deletes_the_given_pairs_and_ignores_absent_ones(repo: DbTagRepo):
    repo.add(NOTES.id, ("a", "b"))
    repo.add(B.id, ("a",))
    repo.remove(NOTES.id, ("a", "missing", "a"))
    assert (repo.on(NOTES.id), repo.on(B.id)) == (("b",), ("a",))


def test_counts_cover_only_the_projects_entities_ascending_by_tag(repo: DbTagRepo):
    repo.add(NOTES.id, ("y", "x"))
    repo.add(B.id, ("x",))
    repo.add(FAR.id, ("x", "z"))
    assert (repo.counts(HOME.id), repo.counts(AWAY.id)) == (
        (TagCount("x", 2), TagCount("y", 1)), (TagCount("x", 1), TagCount("z", 1)))


def test_counts_of_a_project_without_tags_are_empty(repo: DbTagRepo):
    repo.add(FAR.id, ("x",))
    assert repo.counts(HOME.id) == ()


def test_deleting_a_document_deletes_its_tags(client: SqliteClient, repo: DbTagRepo, path: Path):
    repo.add(NOTES.id, ("a",))
    repo.add(B.id, ("a",))
    DbDocumentRepo(client).delete(NOTES.id)
    assert _plain(path, "SELECT entity_id, tag FROM tags") == [(B.id, "a")]


def test_add_to_an_unknown_entity_is_refused_and_stores_nothing(repo: DbTagRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(UNKNOWN, ("a", "b"))
    assert _plain(path, "SELECT entity_id, tag FROM tags") == []


def test_a_failing_row_of_an_add_rolls_back_the_rows_before_it(repo: DbTagRepo):
    with pytest.raises(sqlite3.ProgrammingError):
        repo.add(NOTES.id, ("a", object()))
    assert repo.on(NOTES.id) == ()


def test_a_failing_row_of_a_remove_rolls_back_the_rows_before_it(repo: DbTagRepo):
    repo.add(NOTES.id, ("a", "b"))
    with pytest.raises(sqlite3.ProgrammingError):
        repo.remove(NOTES.id, ("a", object()))
    assert repo.on(NOTES.id) == ("a", "b")


def test_in_project_answers_every_tag_row_of_the_projects_entities_by_entity_then_tag(repo: DbTagRepo):
    repo.add(B.id, ("x",))
    repo.add(NOTES.id, ("b", "a"))
    repo.add(FAR.id, ("z",))
    assert (repo.in_project(HOME.id), repo.in_project(AWAY.id)) == (
        (EntityTag(NOTES.id, "a"), EntityTag(NOTES.id, "b"), EntityTag(B.id, "x")), (EntityTag(FAR.id, "z"),))


def test_in_project_of_a_project_without_tags_or_of_an_unknown_id_is_empty(repo: DbTagRepo):
    repo.add(FAR.id, ("z",))
    assert (repo.in_project(HOME.id), repo.in_project(UNKNOWN)) == ((), ())
