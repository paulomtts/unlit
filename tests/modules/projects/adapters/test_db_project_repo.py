import sqlite3
import threading
from pathlib import Path

import pytest

from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo
from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken
from unlit.modules.projects.domain.published import Project
from unlit.platform.sql.client import Migration, SqliteClient
from unlit.platform.sql.tables.projects import PROJECTS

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
