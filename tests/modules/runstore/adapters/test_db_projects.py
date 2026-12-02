import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.infra.sql.tables.run_projects import RUN_PROJECTS
from unlit.modules.runstore.adapters.db_projects import DbProjects

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
LATER = NOW + timedelta(hours=1)


def _client(path: Path) -> SqliteClient:
    return SqliteClient(path, (Migration(1, RUN_PROJECTS),))


def _pair(tmp_path: Path) -> tuple[SqliteClient, SqliteClient]:
    writer, observer = _client(tmp_path / "runs.db"), _client(tmp_path / "runs.db")
    with writer.connect(), observer.connect():
        pass
    return writer, observer


def _rows(connection: sqlite3.Connection) -> list[tuple]:
    return [tuple(row) for row in connection.execute("SELECT id, repo_dir, created_at FROM projects ORDER BY id").fetchall()]


def _seen(client: SqliteClient) -> list[tuple]:
    with client.connect() as connection:
        return _rows(connection)


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    return repo


def _key(path: Path) -> str:
    return str(LocalFiles().real_path(path))


def _link(repo: Path) -> Path:
    link = repo.parent / "repo-link"
    link.symlink_to(repo, target_is_directory=True)
    return link


def test_register_creates_a_row_and_returns_its_id(tmp_path: Path):
    repo = _repo(tmp_path)
    writer = _client(tmp_path / "runs.db")
    with writer.connect() as connection:
        project_id = DbProjects(writer, LocalFiles()).register(repo, NOW)
        rows = _rows(connection)
    assert (type(project_id), rows) == (int, [(project_id, _key(repo), NOW.isoformat())])


def test_register_is_idempotent_and_keeps_the_first_created_at(tmp_path: Path):
    repo = _repo(tmp_path)
    writer = _client(tmp_path / "runs.db")
    projects = DbProjects(writer, LocalFiles())
    with writer.connect() as connection:
        first = projects.register(repo, NOW)
        connection.commit()
        second = projects.register(repo, LATER)
        rows = _rows(connection)
    assert (second, rows) == (first, [(first, _key(repo), NOW.isoformat())])


@pytest.mark.parametrize("spell", [
    pytest.param(lambda repo: repo / ".", id="a trailing dot names the folder itself"),
    pytest.param(lambda repo: repo / "sub" / "..", id="a child and a parent step name the folder itself"),
    pytest.param(_link, id="a symlink to the folder names the folder itself"),
])
def test_spellings_of_one_folder_share_one_id(tmp_path: Path, spell: Callable[[Path], Path]):
    repo = _repo(tmp_path)
    (repo / "sub").mkdir()
    writer = _client(tmp_path / "runs.db")
    projects = DbProjects(writer, LocalFiles())
    with writer.connect() as connection:
        first = projects.register(repo, NOW)
        again = projects.register(spell(repo), NOW)
        count = len(_rows(connection))
    assert (again, count) == (first, 1)


def test_two_folders_get_two_ids(tmp_path: Path):
    repo = _repo(tmp_path)
    other = tmp_path / "other-repo"
    other.mkdir()
    writer = _client(tmp_path / "runs.db")
    projects = DbProjects(writer, LocalFiles())
    with writer.connect() as connection:
        mine = projects.register(repo, NOW)
        theirs = projects.register(other, NOW)
        keys = [row[1] for row in _rows(connection)]
    assert (mine != theirs, keys) == (True, [_key(repo), _key(other)])


def test_register_never_commits(tmp_path: Path):
    repo = _repo(tmp_path)
    writer, observer = _pair(tmp_path)
    projects = DbProjects(writer, LocalFiles())
    with writer.connect() as connection:
        projects.register(repo, NOW)
        open_after_register = connection.in_transaction
        seen_before_commit = _seen(observer)
        connection.rollback()
        after_rollback = _rows(connection)
        project_id = projects.register(repo, NOW)
        connection.commit()
    assert (open_after_register, seen_before_commit, after_rollback, _seen(observer)) == (
        True, [], [], [(project_id, _key(repo), NOW.isoformat())])


def test_register_outside_a_callers_block_leaves_no_row(tmp_path: Path):
    repo = _repo(tmp_path)
    writer, observer = _pair(tmp_path)
    project_id = DbProjects(writer, LocalFiles()).register(repo, NOW)
    assert (type(project_id), _seen(observer), _seen(writer)) == (int, [], [])


def test_lookup_is_read_only(tmp_path: Path):
    repo = _repo(tmp_path)
    link = _link(repo)
    writer = _client(tmp_path / "runs.db")
    projects = DbProjects(writer, LocalFiles())
    with writer.connect() as connection:
        before = (projects.lookup(repo), connection.in_transaction, _rows(connection))
        project_id = projects.register(repo, NOW)
        connection.commit()
        after = (projects.lookup(repo), projects.lookup(link), connection.in_transaction)
    assert (before, after) == ((None, False, []), (project_id, project_id, False))


def test_register_adopts_a_row_another_connection_inserted_first(tmp_path: Path):
    repo = _repo(tmp_path)
    writer, observer = _pair(tmp_path)
    with observer.connect() as other:
        other.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (_key(repo), NOW.isoformat()))
        other.commit()
        theirs = other.execute("SELECT id FROM projects").fetchone()[0]
    with writer.connect() as connection:
        mine = DbProjects(writer, LocalFiles()).register(repo, LATER)
        rows = _rows(connection)
    assert (mine, rows) == (theirs, [(theirs, _key(repo), NOW.isoformat())])


def test_register_stores_a_folder_that_does_not_exist(tmp_path: Path):
    gone = tmp_path / "gone"
    writer = _client(tmp_path / "runs.db")
    projects = DbProjects(writer, LocalFiles())
    with writer.connect() as connection:
        project_id = projects.register(gone, NOW)
        found = projects.lookup(gone)
        rows = _rows(connection)
    assert (found, rows, gone.exists()) == (project_id, [(project_id, _key(gone), NOW.isoformat())], False)


@pytest.mark.parametrize("folder, expected", [
    pytest.param("repo", 1, id="registered"),
    pytest.param("stranger", None, id="unknown"),
])
def test_lookup_reads_through_a_given_connection(tmp_path: Path, folder, expected):
    repo = _repo(tmp_path)
    (tmp_path / "stranger").mkdir()
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        DbProjects(theirs, LocalFiles()).register(repo, NOW)
        connection.commit()
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = DbProjects(_client(tmp_path / "a" / "runs.db"), LocalFiles()).lookup(tmp_path / folder, connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == (expected, (False, 1), False)
