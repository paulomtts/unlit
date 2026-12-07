import sqlite3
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
from unlit.modules.board.adapters.db_comment_repo import DbCommentRepo
from unlit.modules.board.adapters.db_document_repo import DbDocumentRepo
from unlit.modules.board.adapters.db_issue_repo import DbIssueRepo
from unlit.modules.board.adapters.db_ref_repo import DbRefRepo
from unlit.modules.board.domain.published import Card, Comment, Document, Issue, Owner, Reference, StoredRef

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
K1_ID = "f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1"
K2_ID = "f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2"
KA_ID = "fafafafa-fafa-4faf-8faf-fafafafafafa"
I1_ID = "91919191-9191-4919-8919-919191919191"


def _described(card_id: str, description: str) -> Card:
    return Card(id=card_id, title="t", description=description, status="todo", parent_id=None, created_at=STAMP, updated_at=STAMP)


def _said(comment_id: str, entity_id: str, body: str) -> Comment:
    return Comment(id=comment_id, entity_id=entity_id, author="me", body=body, created_at=STAMP)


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


def test_outgoing_in_groups_by_source_the_references_the_projects_entities_make(repo: DbRefRepo, path: Path):
    repo.add(C1.id, C2.id)
    _link(path, C1.id, C2.id)
    repo.add(C1.id, IA.id)
    repo.add(C1.id, GHOST)
    repo.add(C2.id, DA.id)
    repo.add(IA.id, C1.id)
    home = repo.outgoing_in(HOME.id)
    assert (home, repo.outgoing_in(AWAY.id)) == (
        {C1.id: (Reference(GHOST, None, None, "explicit"), Reference(IA.id, "issue", "Far issue", "explicit"), TO_C2,
                 Reference(C2.id, "card", "Second", "link")),
         C2.id: (Reference(DA.id, "document", "Far notes", "explicit"),)},
        {IA.id: (Reference(C1.id, "card", "First", "explicit"),)},
    )
    assert home == {entity_id: repo.outgoing(entity_id) for entity_id in (C1.id, C2.id)}


def test_incoming_in_groups_by_target_the_references_made_to_the_projects_entities_from_any_project(repo: DbRefRepo, path: Path):
    repo.add(C2.id, C1.id)
    _link(path, C2.id, C1.id)
    repo.add(IA.id, C1.id)
    repo.add(DA.id, C2.id)
    repo.add(C1.id, IA.id)
    repo.add(C1.id, GHOST)
    home = repo.incoming_in(HOME.id)
    assert (home, repo.incoming_in(AWAY.id)) == (
        {C1.id: (Reference(IA.id, "issue", "Far issue", "explicit"), Reference(C2.id, "card", "Second", "explicit"),
                 Reference(C2.id, "card", "Second", "link")),
         C2.id: (Reference(DA.id, "document", "Far notes", "explicit"),)},
        {IA.id: (Reference(C1.id, "card", "First", "explicit"),)},
    )
    assert home == {entity_id: repo.incoming(entity_id) for entity_id in (C1.id, C2.id)}


def test_a_project_whose_entities_make_and_receive_no_reference_has_empty_groups(repo: DbRefRepo):
    repo.add(C1.id, GHOST)
    assert (repo.outgoing_in(AWAY.id), repo.incoming_in(AWAY.id), repo.incoming_in(HOME.id)) == ({}, {}, {})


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


def test_mentioning_finds_each_card_issue_and_commented_entity_of_its_project_once(repo: DbRefRepo, client: SqliteClient):
    cards, comments = DbCardRepo(client), DbCommentRepo(client)
    cards.add(HOME.id, _described(K1_ID, "see [[Notes]]"))
    cards.add(AWAY.id, _described(KA_ID, "see [[notes]]"))
    DbIssueRepo(client).open(HOME.id, Issue(id=I1_ID, title="q", body="read notes", status="open", close_reason=None,
                                            created_at=STAMP, updated_at=STAMP))
    comments.add(_said("e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7", C2.id, "about NOTES"))
    comments.add(_said("e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8", K1_ID, "notes again"))
    comments.add(_said("eaeaeaea-eaea-4eae-8eae-eaeaeaeaeaea", IA.id, "far notes"))
    assert repo.mentioning(HOME.id, "notes") == (I1_ID, C2.id, K1_ID)


def test_mentioning_folds_ascii_letters_only(repo: DbRefRepo, client: SqliteClient):
    DbCardRepo(client).add(HOME.id, _described(K1_ID, "über Äpfel"))
    assert [repo.mentioning(HOME.id, stem) for stem in ("äpfel", "ÜBER", "Äpfel", "PFEL")] == [(), (), (K1_ID,), (K1_ID,)]


def test_mentioning_reads_underscore_percent_and_backslash_literally(repo: DbRefRepo, client: SqliteClient):
    cards = DbCardRepo(client)
    cards.add(HOME.id, _described(K1_ID, "axb"))
    cards.add(HOME.id, _described(K2_ID, "a_b, 100% and c\\d"))
    stems = ("a_b", "x%", "100%", "c\\d", "c\\")
    assert [repo.mentioning(HOME.id, stem) for stem in stems] == [(K2_ID,), (), (K2_ID,), (K2_ID,), (K2_ID,)]


def test_mentioning_nothing_is_empty(repo: DbRefRepo):
    assert repo.mentioning(HOME.id, "notes") == ()


def test_explicit_from_answers_the_explicit_rows_whose_source_the_project_owns_by_source_then_target(repo: DbRefRepo, path: Path):
    repo.add(C2.id, C1.id)
    repo.add(C1.id, IA.id)
    repo.add(C1.id, GHOST)
    repo.add(IA.id, C1.id)
    _link(path, C1.id, C2.id)
    assert (repo.explicit_from(HOME.id), repo.explicit_from(AWAY.id)) == (
        (StoredRef(C1.id, GHOST, "explicit"), StoredRef(C1.id, IA.id, "explicit"), StoredRef(C2.id, C1.id, "explicit")),
        (StoredRef(IA.id, C1.id, "explicit"),))


def test_explicit_from_of_a_project_with_only_link_rows_or_none_is_empty(repo: DbRefRepo, path: Path):
    _link(path, C1.id, C2.id)
    assert (repo.explicit_from(HOME.id), repo.explicit_from(AWAY.id)) == ((), ())
