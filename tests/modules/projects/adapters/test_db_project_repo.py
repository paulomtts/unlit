import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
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
from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo
from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken
from unlit.modules.projects.domain.published import Project

FIRST = Project(id="9d8c7b6a-5f4e-4d3c-8b2a-1f0e9d8c7b6a", name="myrepo", root_path="/r/myrepo",
                created_at="2026-01-02T03:04:05.000006+00:00")
SECOND = Project(id="5b6c7d8e-9f0a-4b1c-8d2e-3f4a5b6c7d8e", name="other", root_path="/r/other",
                 created_at="2026-03-04T05:06:07+00:00")


def _client(path: Path) -> SqliteClient:
    return SqliteClient(path, (Migration(1, PROJECTS),))


def _repo(path: Path) -> DbProjectRepo:
    return DbProjectRepo(_client(path))


def _plain(path: Path, sql: str) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def test_a_new_project_is_stored_and_answered_as_stored(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    assert (repo.register(FIRST), repo.all()) == (FIRST, [FIRST])


def test_a_second_register_of_a_root_keeps_its_id_and_created_at_and_takes_the_name(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    again = Project(id="11111111-2222-4333-8444-555555555555", name="renamed", root_path=FIRST.root_path,
                    created_at="2026-12-01T00:00:00+00:00")
    kept = Project(id=FIRST.id, name="renamed", root_path=FIRST.root_path, created_at=FIRST.created_at)
    assert (repo.register(again), repo.all()) == (kept, [kept])


def test_all_answers_every_project_oldest_first(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(SECOND)
    repo.register(FIRST)
    assert repo.all() == [FIRST, SECOND]


def test_all_on_an_empty_store_is_empty(tmp_path: Path):
    assert _repo(tmp_path / "unlit.db").all() == []


def test_a_registration_is_seen_by_another_client_of_the_file(tmp_path: Path):
    _repo(tmp_path / "unlit.db").register(FIRST)
    assert _repo(tmp_path / "unlit.db").all() == [FIRST]


def test_the_folders_of_the_file_are_created_when_missing(tmp_path: Path):
    path = tmp_path / "a" / "b" / "unlit.db"
    _repo(path).all()
    assert path.is_file()


def test_building_a_client_touches_nothing(tmp_path: Path):
    _client(tmp_path / "data" / "unlit.db")
    assert not (tmp_path / "data").exists()


def test_a_connection_is_in_wal_mode_with_foreign_keys_on(tmp_path: Path):
    with _client(tmp_path / "unlit.db").connect() as connection:
        modes = (connection.execute("PRAGMA journal_mode").fetchone()[0], connection.execute("PRAGMA foreign_keys").fetchone()[0])
    assert modes == ("wal", 1)


def test_the_store_is_at_the_newest_version_after_the_first_open(tmp_path: Path):
    _repo(tmp_path / "unlit.db").all()
    assert _plain(tmp_path / "unlit.db", "PRAGMA user_version") == [(1,)]


def test_concurrent_first_opens_of_a_new_file_all_succeed(tmp_path: Path):
    for attempt in range(20):
        path = tmp_path / f"new{attempt}" / "unlit.db"
        barrier = threading.Barrier(4, timeout=20)
        errors: list[BaseException] = []

        def open_it(path: Path = path, barrier: threading.Barrier = barrier, errors: list[BaseException] = errors) -> None:
            try:
                barrier.wait()
                _repo(path).all()
            except BaseException as error:
                errors.append(error)

        threads = [threading.Thread(target=open_it) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert (attempt, errors, _plain(path, "PRAGMA user_version")) == (attempt, [], [(1,)])


def test_a_migration_another_client_applied_is_not_applied_again(tmp_path: Path):
    _repo(tmp_path / "unlit.db").all()
    assert (_repo(tmp_path / "unlit.db").all(), _plain(tmp_path / "unlit.db", "PRAGMA user_version")) == ([], [(1,)])


def test_a_failing_migration_leaves_nothing_behind(tmp_path: Path):
    path = tmp_path / "unlit.db"
    with pytest.raises(sqlite3.OperationalError):
        with SqliteClient(path, (Migration(1, (*PROJECTS, "NOT SQL")),)).connect():
            pass
    assert (_plain(path, "PRAGMA user_version"), _plain(path, "SELECT name FROM sqlite_master")) == ([(0,)], [])


def test_a_relink_by_id_moves_the_root_and_keeps_the_rest(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    moved = Project(id=FIRST.id, name=FIRST.name, root_path="/r/moved", created_at=FIRST.created_at)
    assert (repo.relink(FIRST.id, "/r/new/" + FIRST.id, "/r/moved", None), repo.all()) == (moved, [moved])


def test_after_a_relink_the_old_root_finds_no_project(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.relink(FIRST.id, None, "/r/moved", None)
    with pytest.raises(ProjectNotFound):
        repo.relink("/r/myrepo", "/r/myrepo", "/r/elsewhere", None)


def test_a_relink_with_a_name_renames(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    assert repo.relink(FIRST.id, None, "/r/moved", "renamed").name == "renamed"


def test_a_relink_by_old_root_finds_the_project_when_no_id_matches(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    assert repo.relink("../myrepo", "/r/myrepo", "/r/moved", None).id == FIRST.id


def test_a_relink_of_an_unknown_reference_raises_not_found_and_changes_nothing(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    with pytest.raises(ProjectNotFound) as caught:
        repo.relink("0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d", None, "/r/moved", "renamed")
    assert (caught.value.ref, repo.all()) == ("0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d", [FIRST])


def test_a_relink_onto_another_projects_root_raises_root_taken_and_leaves_the_store_writable(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.register(SECOND)
    with pytest.raises(ProjectRootTaken) as caught:
        repo.relink(FIRST.id, None, SECOND.root_path, "renamed")
    assert (caught.value.root_path, caught.value.other, repo.all()) == (SECOND.root_path, SECOND, [FIRST, SECOND])
    third = Project(id="11111111-2222-4333-8444-555555555555", name="third", root_path="/r/third",
                    created_at="2026-12-01T00:00:00+00:00")
    assert repo.register(third) == third


def test_a_relink_to_the_root_it_has_answers_it_unchanged(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    assert (repo.relink(FIRST.id, None, FIRST.root_path, None), repo.all()) == (FIRST, [FIRST])


def test_a_relink_is_seen_by_another_client_of_the_file(tmp_path: Path):
    _repo(tmp_path / "unlit.db").register(FIRST)
    _repo(tmp_path / "unlit.db").relink(FIRST.id, None, "/r/moved", None)
    assert _plain(tmp_path / "unlit.db", "SELECT id, root_path FROM projects") == [(FIRST.id, "/r/moved")]


def test_a_relink_by_id_wins_over_an_old_root_held_by_another_project(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.register(SECOND)
    assert repo.relink(FIRST.id, SECOND.root_path, "/r/moved", None).id == FIRST.id


THIRD = Project(id="11111111-2222-4333-8444-555555555555", name="third", root_path="/r/third", created_at="2026-12-01T00:00:00+00:00")
BOARD = Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *COMMENTS, *TAGS, *BLOCKED_BY, *REFS))
OWNED = ("entities", "cards", "issues", "documents", "comments", "tags")


def _board(path: Path) -> DbProjectRepo:
    return DbProjectRepo(SqliteClient(path, (BOARD,)))


def _seed(path: Path, *statements: tuple[str, tuple]) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        for sql, parameters in statements:
            connection.execute(sql, parameters)
        connection.commit()
    finally:
        connection.close()


def _entity(id: str, kind: str, project_id: str) -> tuple[str, tuple]:
    return "INSERT INTO entities (id, kind, project_id) VALUES (?, ?, ?)", (id, kind, project_id)


def _card(id: str, project_id: str) -> tuple[tuple[str, tuple], ...]:
    return (_entity(id, "card", project_id),
            ("INSERT INTO cards (id, title, status, created_at, updated_at) VALUES (?, 't', 'todo', 'now', 'now')", (id,)))


def _owned(project_id: str, n: str) -> tuple[tuple[str, tuple], ...]:
    return (
        *_card(f"c{n}", project_id),
        _entity(f"i{n}", "issue", project_id),
        ("INSERT INTO issues (id, title, status, created_at, updated_at) VALUES (?, 'i', 'open', 'now', 'now')", (f"i{n}",)),
        _entity(f"d{n}", "document", project_id),
        ("INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
         "VALUES (?, ?, 'T', ?, ?, 'h', 'now', 'now')", (f"d{n}", project_id, f"docs/d{n}.md", f"d{n}")),
        ("INSERT INTO comments (id, entity_id, author, body, created_at) VALUES (?, ?, 'me', 'hi', 'now')", (f"k{n}", f"c{n}")),
        ("INSERT INTO tags (entity_id, tag) VALUES (?, 'design')", (f"d{n}",)),
    )


def _ids(path: Path, table: str) -> list[str]:
    column = "entity_id" if table == "tags" else "id"
    return [row[0] for row in _plain(path, f"SELECT {column} FROM {table} ORDER BY 1")]


def test_by_id_answers_the_stored_project(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.register(SECOND)
    assert repo.by_id(SECOND.id) == SECOND


@pytest.mark.parametrize("project_id", [
    pytest.param("0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d", id="an unknown id"),
    pytest.param("/r/myrepo", id="a root path given as an id"),
])
def test_by_id_answers_none_for_an_id_no_project_has(tmp_path: Path, project_id):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    assert repo.by_id(project_id) is None


def test_deepest_answers_the_project_at_an_exact_root(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.register(SECOND)
    assert repo.deepest(("/r/other/sub", "/r/other", "/r", "/")) == SECOND


@pytest.mark.parametrize("order", [pytest.param((0, 1), id="outer first"), pytest.param((1, 0), id="inner first")])
def test_deepest_answers_the_longest_matching_root_whatever_the_registration_order(tmp_path: Path, order):
    outer = Project(id=FIRST.id, name="outer", root_path="/r/outer", created_at=FIRST.created_at)
    inner = Project(id=SECOND.id, name="inner", root_path="/r/outer/inner", created_at=SECOND.created_at)
    repo = _repo(tmp_path / "unlit.db")
    for index in order:
        repo.register((outer, inner)[index])
    assert repo.deepest(("/r/outer/inner/x", "/r/outer/inner", "/r/outer", "/r", "/")) == inner


@pytest.mark.parametrize("roots", [
    pytest.param((), id="no candidate"),
    pytest.param(("/r/myrepo2", "/r", "/"), id="a root that is a string prefix of a candidate (brd test_master.py:388)"),
    pytest.param(("/r/axb/x", "/r/axb", "/r", "/"), id="an underscore in a root is not a wildcard (brd test_master.py:422)"),
    pytest.param(("/r/a_yzb", "/r", "/"), id="a percent in a root is not a wildcard (brd test_master.py:422)"),
])
def test_deepest_answers_none_without_an_exact_match(tmp_path: Path, roots):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.register(Project(id=SECOND.id, name="odd", root_path="/r/a_%b", created_at=SECOND.created_at))
    assert repo.deepest(roots) is None


def test_deepest_finds_a_root_holding_a_percent_and_an_underscore(tmp_path: Path):
    odd = Project(id=SECOND.id, name="odd", root_path="/r/a_%b", created_at=SECOND.created_at)
    repo = _repo(tmp_path / "unlit.db")
    repo.register(odd)
    assert repo.deepest(("/r/a_%b/x", "/r/a_%b", "/r", "/")) == odd


def test_deepest_reaches_a_project_at_the_filesystem_root(tmp_path: Path):
    top = Project(id=FIRST.id, name="", root_path="/", created_at=FIRST.created_at)
    repo = _repo(tmp_path / "unlit.db")
    repo.register(top)
    assert repo.deepest(("/r/x", "/r", "/")) == top


def test_reading_writes_nothing_and_leaves_no_transaction_open(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _repo(path)
    repo.register(FIRST)
    before = _plain(path, "SELECT * FROM projects")
    found = (repo.by_id(FIRST.id), repo.by_id("nope"), repo.deepest((FIRST.root_path,)), repo.deepest(("/nope",)))
    assert (found, _plain(path, "SELECT * FROM projects")) == ((FIRST, None, FIRST, None), before)
    assert repo.register(THIRD) == THIRD


def test_forget_deletes_the_project_and_what_it_owns_and_answers_its_documents(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _board(path)
    repo.register(FIRST)
    repo.register(SECOND)
    _seed(path, *_owned(FIRST.id, "1"), *_owned(SECOND.id, "2"))
    assert repo.forget(FIRST.id) == ("d1",)
    assert (repo.all(), [_ids(path, table) for table in OWNED]) == (
        [SECOND], [["c2", "d2", "i2"], ["c2"], ["i2"], ["d2"], ["k2"], ["d2"]])


def test_forget_keeps_edges_from_other_projects_and_cascades_its_own(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _board(path)
    repo.register(FIRST)
    repo.register(SECOND)
    edges = [("b1", "a1"), ("b1", "b2"), ("a1", "b2")]
    _seed(path, *_card("a1", FIRST.id), *_card("b1", SECOND.id), *_card("b2", SECOND.id),
          *(("INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", edge) for edge in edges),
          *(("INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')", edge) for edge in edges))
    repo.forget(FIRST.id)
    assert (set(_plain(path, "SELECT card_id, blocks_on_id FROM blocked_by")), set(_plain(path, "SELECT src_id, dst_id FROM refs"))) == (
        {("b1", "a1"), ("b1", "b2")}, {("b1", "a1"), ("b1", "b2")})


def test_forget_of_an_unknown_id_answers_nothing_changes_nothing_and_holds_no_lock(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _board(path)
    repo.register(FIRST)
    _seed(path, *_owned(FIRST.id, "1"))
    assert (repo.forget("0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"), repo.all(), _ids(path, "entities")) == ((), [FIRST], ["c1", "d1", "i1"])
    assert repo.register(THIRD) == THIRD


def test_forget_of_a_project_without_documents_answers_none(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _board(path)
    repo.register(FIRST)
    _seed(path, *_card("c1", FIRST.id))
    assert (repo.forget(FIRST.id), repo.all(), _ids(path, "entities")) == ((), [], [])


class _KeepOpenClient:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        yield self._connection


def test_a_refused_register_rolls_its_own_transaction_back_and_leaves_the_rows_alone():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    for statement in PROJECTS:
        connection.execute(statement)
    repo = DbProjectRepo(_KeepOpenClient(connection))
    repo.register(FIRST)
    clash = Project(id=FIRST.id, name="clash", root_path="/r/elsewhere", created_at=FIRST.created_at)
    with pytest.raises(sqlite3.IntegrityError):
        repo.register(clash)
    rows = connection.execute("SELECT id, name, root_path, created_at FROM projects").fetchall()
    assert (connection.in_transaction, [tuple(row) for row in rows]) == (
        False, [(FIRST.id, FIRST.name, FIRST.root_path, FIRST.created_at)])
