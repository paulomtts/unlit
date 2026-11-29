import sqlite3
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.db_comment_repo import DbCommentRepo
from unlit.modules.board.adapters.db_issue_repo import DbIssueRepo
from unlit.modules.board.domain.published import Card, Comment, Issue, Owner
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
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
CARD = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="Work", description=None, status="todo", parent_id=None,
            created_at=OLD, updated_at=OLD)
OTHER = Card(id="c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2", title="Other", description=None, status="todo", parent_id=None,
             created_at=OLD, updated_at=OLD)
ISSUE = Issue(id="91919191-9191-4919-8919-919191919191", title="Q", body=None, status="open", close_reason=None, created_at=OLD,
              updated_at=OLD)
M1_ID = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
M2_ID = "e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8"
M3_ID = "e9e9e9e9-e9e9-4e9e-8e9e-e9e9e9e9e9e9"
M4_ID = "eaeaeaea-eaea-4eae-8eae-eaeaeaeaeaea"
AWAY_ID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
FAR = Card(id="c3c3c3c3-c3c3-4c3c-8c3c-c3c3c3c3c3c3", title="Far", description=None, status="todo", parent_id=None,
           created_at=OLD, updated_at=OLD)


def _comment(id: str = M1_ID, entity_id: str = CARD.id, body: str = "b", created_at: str = OLD) -> Comment:
    return Comment(id=id, entity_id=entity_id, author="bob", body=body, created_at=created_at)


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
def client(path: Path) -> SqliteClient:
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *BLOCKED_BY, *REFS, *COMMENTS,
                                               *TAGS)),))
    with client.connect() as connection:
        connection.execute(
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, '/r/home', '2026-01-02T03:04:05+00:00')",
            (HOME.id, HOME.name),
        )
        connection.commit()
    return client


@pytest.fixture
def cards(client: SqliteClient) -> DbCardRepo:
    repo = DbCardRepo(client)
    repo.add(HOME.id, CARD)
    repo.add(HOME.id, OTHER)
    return repo


@pytest.fixture
def issues(client: SqliteClient, cards: DbCardRepo) -> DbIssueRepo:
    repo = DbIssueRepo(client)
    repo.open(HOME.id, ISSUE)
    return repo


@pytest.fixture
def repo(client: SqliteClient, cards: DbCardRepo, issues: DbIssueRepo) -> DbCommentRepo:
    return DbCommentRepo(client)


@pytest.fixture
def far(client: SqliteClient, cards: DbCardRepo) -> Card:
    with client.connect() as connection:
        connection.execute(
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, 'away', '/r/away', '2026-01-02T03:04:05+00:00')",
            (AWAY_ID,),
        )
        connection.commit()
    cards.add(AWAY_ID, FAR)
    return FAR


def test_add_writes_one_row_read_back_verbatim_by_a_plain_connection_and_by_on(repo: DbCommentRepo, path: Path):
    comment = _comment(body="line one\nline two  \n")
    repo.add(comment)
    row = _plain(path, "SELECT id, entity_id, author, body, created_at FROM comments")
    assert (row, repo.on(CARD.id)) == ([(M1_ID, CARD.id, "bob", "line one\nline two  \n", OLD)], (comment,))


def test_on_answers_oldest_first_then_in_the_order_stored_not_by_id(repo: DbCommentRepo):
    late, first, second = _comment(M1_ID, created_at=LATER), _comment(M3_ID), _comment(M2_ID)
    for comment in (late, first, second):
        repo.add(comment)
    assert repo.on(CARD.id) == (first, second, late)


def test_on_of_an_entity_with_none_or_of_an_unknown_id_is_empty(repo: DbCommentRepo):
    repo.add(_comment())
    assert (repo.on(OTHER.id), repo.on(UNKNOWN)) == ((), ())


def test_on_answers_only_that_entitys_comments(repo: DbCommentRepo):
    on_card, on_issue = _comment(M1_ID), _comment(M2_ID, entity_id=ISSUE.id)
    repo.add(on_card)
    repo.add(on_issue)
    assert (repo.on(CARD.id), repo.on(ISSUE.id)) == ((on_card,), (on_issue,))


def test_add_on_an_id_that_is_no_entity_raises_and_stores_nothing(repo: DbCommentRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(_comment(entity_id=UNKNOWN))
    assert _plain(path, "SELECT id FROM comments") == []


def test_deleting_a_card_deletes_its_comments(repo: DbCommentRepo, cards: DbCardRepo, path: Path):
    repo.add(_comment(M1_ID))
    repo.add(_comment(M2_ID, entity_id=OTHER.id))
    cards.delete((CARD.id,))
    assert (repo.on(CARD.id), _plain(path, "SELECT id FROM comments")) == ((), [(M2_ID,)])


def test_deleting_an_issue_deletes_its_comments(repo: DbCommentRepo, issues: DbIssueRepo, path: Path):
    repo.add(_comment(M1_ID, entity_id=ISSUE.id))
    issues.delete(ISSUE.id)
    assert (repo.on(ISSUE.id), _plain(path, "SELECT id FROM comments")) == ((), [])


def test_get_round_trips_every_field_verbatim(repo: DbCommentRepo):
    comment = _comment(body="  spaced\n\nbody\n")
    repo.add(comment)
    assert repo.get(M1_ID) == comment


def test_get_of_an_unknown_id_or_a_prefix_or_an_entity_id_is_none(repo: DbCommentRepo):
    repo.add(_comment())
    assert (repo.get(UNKNOWN), repo.get(M1_ID[:8]), repo.get(CARD.id)) == (None, None, None)


def test_delete_removes_exactly_that_comment(repo: DbCommentRepo):
    kept = _comment(M2_ID)
    repo.add(_comment(M1_ID))
    repo.add(kept)
    repo.delete(M1_ID)
    assert (repo.get(M1_ID), repo.on(CARD.id)) == (None, (kept,))


def test_delete_of_an_unknown_id_changes_nothing(repo: DbCommentRepo):
    comment = _comment()
    repo.add(comment)
    repo.delete(UNKNOWN)
    assert repo.on(CARD.id) == (comment,)


def test_in_project_answers_the_projects_comments_oldest_first_then_in_the_order_stored(repo: DbCommentRepo, far: Card):
    late, first, second = _comment(M1_ID, created_at=LATER), _comment(M3_ID), _comment(M2_ID, entity_id=ISSUE.id)
    away = _comment(M4_ID, entity_id=far.id)
    for comment in (late, first, away, second):
        repo.add(comment)
    assert (repo.in_project(HOME.id), repo.in_project(AWAY_ID)) == ((first, second, late), (away,))


def test_in_project_of_a_project_without_comments_or_of_an_unknown_id_is_empty(repo: DbCommentRepo, far: Card):
    repo.add(_comment())
    assert (repo.in_project(AWAY_ID), repo.in_project(UNKNOWN)) == ((), ())
