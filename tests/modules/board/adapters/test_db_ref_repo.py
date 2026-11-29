import sqlite3
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.db_document_repo import DbDocumentRepo
from unlit.modules.board.adapters.db_issue_repo import DbIssueRepo
from unlit.modules.board.adapters.db_ref_repo import DbRefRepo
from unlit.modules.board.domain.published import Card, Document, Issue, Owner, Reference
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
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
C1 = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="First", description=None, status="todo", parent_id=None,
          created_at=STAMP, updated_at=STAMP)
C2 = Card(id="c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2", title="Second", description=None, status="todo", parent_id=None,
          created_at=STAMP, updated_at=STAMP)
IA = Issue(id="9a9a9a9a-9a9a-49a9-89a9-9a9a9a9a9a9a", title="Far issue", body=None, status="open", close_reason=None,
           created_at=STAMP, updated_at=STAMP)
DA = Document(id="dadadada-dada-4ada-8ada-dadadadadada", title="Far notes", source_path="docs/far.md", stem="far", content_hash="h",
              created_at=STAMP, updated_at=STAMP)
TO_C2 = Reference(C2.id, "card", "Second", "explicit")


def _plain(path: Path, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        rows = connection.execute(sql, parameters).fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


def _rows(path: Path) -> list[tuple]:
    return _plain(path, "SELECT src_id, dst_id, origin FROM refs ORDER BY src_id, dst_id, origin")


def _link(path: Path, src_id: str, dst_id: str) -> None:
    _plain(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'link')", src_id, dst_id)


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
    cards = DbCardRepo(client)
    cards.add(HOME.id, C1)
    cards.add(HOME.id, C2)
    DbIssueRepo(client).open(AWAY.id, IA)
    DbDocumentRepo(client).add(AWAY.id, DA)
    return client


@pytest.fixture
def repo(client: SqliteClient) -> DbRefRepo:
    return DbRefRepo(client)


def test_add_stores_one_explicit_row_and_a_repeat_is_ignored(repo: DbRefRepo, path: Path):
    repo.add(C1.id, C2.id)
    repo.add(C1.id, C2.id)
    assert _rows(path) == [(C1.id, C2.id, "explicit")]


def test_add_beside_a_link_row_keeps_both(repo: DbRefRepo, path: Path):
    _link(path, C1.id, C2.id)
    repo.add(C1.id, C2.id)
    assert _rows(path) == [(C1.id, C2.id, "explicit"), (C1.id, C2.id, "link")]


def test_add_from_an_id_that_is_no_entity_raises_stores_nothing_and_leaves_no_lock(repo: DbRefRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.add(GHOST, C1.id)
    repo.add(C1.id, GHOST)
    assert _rows(path) == [(C1.id, GHOST, "explicit")]


def test_remove_deletes_only_the_explicit_row(repo: DbRefRepo, path: Path):
    _link(path, C1.id, C2.id)
    repo.add(C1.id, C2.id)
    repo.remove(C1.id, C2.id)
    repo.remove(C1.id, C2.id)
    repo.remove(C2.id, C1.id)
    assert _rows(path) == [(C1.id, C2.id, "link")]


def test_outgoing_is_explicit_then_link_by_target_id_each_described_whichever_project_owns_it(repo: DbRefRepo, path: Path):
    _link(path, C1.id, C2.id)
    repo.add(C1.id, DA.id)
    repo.add(C1.id, C2.id)
    repo.add(C1.id, IA.id)
    assert repo.outgoing(C1.id) == (Reference(IA.id, "issue", "Far issue", "explicit"), TO_C2,
                                    Reference(DA.id, "document", "Far notes", "explicit"), Reference(C2.id, "card", "Second", "link"))


def test_a_target_that_is_no_entity_reads_none(repo: DbRefRepo):
    repo.add(C1.id, GHOST)
    repo.add(C1.id, C2.id)
    assert repo.outgoing(C1.id) == (Reference(GHOST, None, None, "explicit"), TO_C2)


def test_incoming_is_explicit_then_link_by_source_id_each_describing_the_source(repo: DbRefRepo, path: Path):
    _link(path, C2.id, C1.id)
    repo.add(DA.id, C1.id)
    repo.add(IA.id, C1.id)
    assert repo.incoming(C1.id) == (Reference(IA.id, "issue", "Far issue", "explicit"),
                                    Reference(DA.id, "document", "Far notes", "explicit"), Reference(C2.id, "card", "Second", "link"))


def test_an_entity_without_references_and_an_unknown_id_have_none(repo: DbRefRepo):
    repo.add(C2.id, IA.id)
    assert (repo.outgoing(C1.id), repo.incoming(C1.id), repo.outgoing(GHOST), repo.incoming(GHOST)) == ((), (), (), ())


def test_a_deleted_source_takes_its_rows_with_it(repo: DbRefRepo, client: SqliteClient, path: Path):
    repo.add(C2.id, C1.id)
    repo.add(C2.id, GHOST)
    DbCardRepo(client).delete([C2.id])
    assert (_rows(path), repo.incoming(C1.id)) == ([], ())


def test_relink_replaces_only_the_link_rows_of_its_source(repo: DbRefRepo, path: Path):
    repo.add(C1.id, C2.id)
    _link(path, C1.id, GHOST)
    _link(path, C2.id, C1.id)
    repo.relink(C1.id, (C2.id, IA.id))
    assert _rows(path) == [(C1.id, IA.id, "link"), (C1.id, C2.id, "explicit"), (C1.id, C2.id, "link"), (C2.id, C1.id, "link")]


def test_relink_twice_gives_the_same_rows(repo: DbRefRepo, path: Path):
    repo.relink(C1.id, (C2.id,))
    repo.relink(C1.id, (C2.id,))
    assert _rows(path) == [(C1.id, C2.id, "link")]


def test_relink_with_no_target_only_deletes(repo: DbRefRepo, path: Path):
    repo.add(C1.id, C2.id)
    _link(path, C1.id, C2.id)
    repo.relink(C1.id, ())
    assert _rows(path) == [(C1.id, C2.id, "explicit")]


def test_relink_given_an_id_twice_raises_keeps_the_old_rows_and_leaves_no_lock(repo: DbRefRepo, path: Path):
    _link(path, C1.id, GHOST)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        repo.relink(C1.id, (C2.id, C2.id))
    repo.add(C2.id, C1.id)
    assert _rows(path) == [(C1.id, GHOST, "link"), (C2.id, C1.id, "explicit")]


def test_relink_from_an_id_that_is_no_entity_raises_and_stores_nothing(repo: DbRefRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.relink(GHOST, (C1.id,))
    assert _rows(path) == []
