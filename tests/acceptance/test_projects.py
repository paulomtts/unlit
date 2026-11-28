import json
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

KEYS = ["id", "name", "root_path", "created_at"]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch) -> Path:
    folder = tmp_path / "myrepo"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return folder


def _store(settings: Settings) -> Path:
    return settings.data_dir / "unlit.db"


def _query(settings: Settings, sql: str) -> list[tuple]:
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def _data(result) -> object:
    assert (result.exit_code, result.stderr) == (0, "")
    document = json.loads(result.stdout)
    assert (list(document), document["ok"], result.stdout.count("\n")) == (["ok", "data"], True, 1)
    return document["data"]


def test_init_registers_the_working_directory_under_its_name(client, settings, repo: Path):
    project = _data(client(["init"]))
    assert (list(project), project["name"], project["root_path"]) == (KEYS, "myrepo", str(repo))
    assert (str(UUID(project["id"], version=4)), datetime.fromisoformat(project["created_at"]).tzinfo is not None) == (project["id"], True)
    assert (list(repo.iterdir()), _query(settings, "SELECT name, root_path FROM projects")) == ([], [("myrepo", str(repo))])


def test_init_leaves_the_files_of_the_folder_as_they_are(client, repo: Path):
    (repo / ".gitignore").write_bytes(b"node_modules/\n")
    (repo / ".brd").write_bytes(b"legacy marker\n")
    _data(client(["init"]))
    assert sorted((path.name, path.read_bytes()) for path in repo.iterdir()) == [
        (".brd", b"legacy marker\n"), (".gitignore", b"node_modules/\n"),
    ]


def test_init_with_a_name_registers_that_name(client, repo: Path):
    assert _data(client(["init", "--name", "custom-name"]))["name"] == "custom-name"


def test_init_again_keeps_the_id_and_created_at_and_takes_the_name(client, repo: Path):
    first = _data(client(["init"]))
    second = _data(client(["init", "--name", "renamed"]))
    assert second == {**first, "name": "renamed"}
    assert _data(client(["projects"])) == [second]
    assert list(_data(client(["projects"]))[0]) == KEYS


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_init_pretty_is_text_holding_the_name(client, repo: Path, flag):
    result = client(["init", flag])
    assert (result.exit_code, result.stdout.startswith("{'id': '"), "myrepo" in result.stdout) == (0, True, True)


def test_projects_lists_what_init_registered(client, repo: Path):
    project = _data(client(["init"]))
    assert _data(client(["projects"])) == [project]


def test_projects_on_a_fresh_store_is_empty_and_creates_the_store(client, settings, repo: Path):
    assert (_data(client(["projects"])), _store(settings).is_file()) == ([], True)


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_projects_pretty_is_text_holding_the_name_and_the_id(client, repo: Path, flag):
    project = _data(client(["init"]))
    result = client(["projects", flag])
    assert (result.exit_code, result.stdout.startswith("[{'id': '"), "myrepo" in result.stdout, project["id"] in result.stdout) == (
        0, True, True, True)


def test_a_folder_inside_a_project_is_a_project_of_its_own(client, repo: Path, monkeypatch):
    outer = _data(client(["init"]))
    inner_folder = repo / "sub"
    inner_folder.mkdir()
    monkeypatch.chdir(inner_folder)
    inner = _data(client(["init"]))
    assert (inner["name"], inner["root_path"], inner["id"] != outer["id"]) == ("sub", str(inner_folder), True)
    assert sorted(project["root_path"] for project in _data(client(["projects"]))) == sorted([str(repo), str(inner_folder)])


def test_a_name_with_accents_and_a_quote_comes_back_from_the_store_as_given(client, repo: Path):
    result = client(["init", "--name", "café d'été"])
    assert "\\u00e9" in result.stdout
    assert [project["name"] for project in _data(client(["projects"]))] == ["café d'été"]


def test_after_the_first_command_the_store_is_at_version_1_in_wal_mode(client, settings, repo: Path):
    _data(client(["init"]))
    assert (_query(settings, "PRAGMA user_version"), _query(settings, "PRAGMA journal_mode")) == ([(1,)], [("wal",)])


@pytest.mark.parametrize("args", [
    pytest.param(["profile", "explain", "run.isolation"], id="a profile command creates no store"),
    pytest.param(["--version"], id="the version flag creates no store"),
    pytest.param(["--help"], id="the help creates no store"),
])
def test_commands_without_the_store_leave_the_data_folder_absent(client, settings, repo: Path, args):
    assert (client(args).exit_code, settings.data_dir.exists()) == (0, False)


def test_a_data_folder_that_cannot_be_made_fails_with_the_error_and_prints_nothing(tmp_path: Path, repo: Path):
    blocker = tmp_path / "a-file"
    blocker.write_text("not a folder", encoding="utf-8")
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(blocker)}))
    result = CliRunner().invoke(app.cli, ["init"], obj=app)
    assert (result.exit_code != 0, isinstance(result.exception, OSError), result.stdout) == (True, True, "")


def test_a_working_directory_that_is_gone_fails_with_the_error(client, repo: Path):
    repo.rmdir()
    result = client(["init"])
    assert (result.exit_code != 0, isinstance(result.exception, FileNotFoundError), result.stdout) == (True, True, "")
