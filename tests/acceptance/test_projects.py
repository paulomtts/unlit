import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.main import main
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


SCHEMA = """
CREATE TABLE projects (
    id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL,
    root_path TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE entities (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('card', 'issue', 'document')),
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE
);
CREATE TABLE cards (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL CHECK (status IN ('todo', 'in_progress', 'done', 'merged', 'canceled', 'archived')),
    parent_id TEXT REFERENCES cards(id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE issues (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    body TEXT,
    status TEXT NOT NULL CHECK (status IN ('open', 'closed')),
    close_reason TEXT CHECK (close_reason IN ('resolved', 'wontfix', 'duplicate')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE documents (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    project_id TEXT NOT NULL,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL,
    stem TEXT NOT NULL COLLATE NOCASE,
    content_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (project_id, source_path),
    UNIQUE (project_id, stem COLLATE NOCASE)
);
CREATE TABLE comments (
    id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    author TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE tags (
    entity_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    PRIMARY KEY (entity_id, tag)
);
CREATE TABLE blocked_by (
    card_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    blocks_on_id TEXT NOT NULL,
    PRIMARY KEY (card_id, blocks_on_id)
);
CREATE TABLE refs (
    src_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    dst_id TEXT NOT NULL,
    origin TEXT NOT NULL CHECK (origin IN ('explicit', 'link')),
    PRIMARY KEY (src_id, dst_id, origin)
);
CREATE INDEX entities_project ON entities(project_id, kind);
CREATE INDEX blocked_by_target ON blocked_by(blocks_on_id);
CREATE INDEX refs_target ON refs(dst_id);
CREATE INDEX cards_parent ON cards(parent_id, created_at);
CREATE TRIGGER documents_project_insert BEFORE INSERT ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END;
CREATE TRIGGER documents_project_update BEFORE UPDATE OF id, project_id ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END;
CREATE TRIGGER cards_parent_project_insert BEFORE INSERT ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END;
CREATE TRIGGER cards_parent_project_update BEFORE UPDATE OF parent_id ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END;
"""
TABLES = ("projects", "entities", "cards", "issues", "documents", "comments", "tags", "blocked_by", "refs")


@pytest.fixture
def store(client, settings, repo: Path):
    _data(client(["init"]))
    connection = sqlite3.connect(_store(settings))
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("INSERT INTO projects (id, name, root_path, created_at) VALUES ('p1', 'one', '/p1', 'now')")
    connection.execute("INSERT INTO projects (id, name, root_path, created_at) VALUES ('p2', 'two', '/p2', 'now')")
    connection.commit()
    yield connection
    connection.close()


@pytest.fixture
def reference():
    connection = sqlite3.connect(":memory:")
    connection.executescript(SCHEMA)
    yield connection
    connection.close()


def _objects(connection: sqlite3.Connection) -> set[tuple[str, str, str]]:
    rows = connection.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_autoindex_%'")
    return {(kind, name, " ".join(sql.split())) for kind, name, sql in rows}


def _shape(connection: sqlite3.Connection, table: str) -> tuple[list, list, list, list]:
    indexes = sorted(row[1:] for row in connection.execute(f"PRAGMA index_list({table})"))
    return (
        connection.execute(f"PRAGMA table_info({table})").fetchall(),
        sorted(connection.execute(f"PRAGMA foreign_key_list({table})").fetchall()),
        indexes,
        [connection.execute(f"PRAGMA index_xinfo({index[0]})").fetchall() for index in indexes],
    )


def _rows(connection: sqlite3.Connection) -> dict[str, list]:
    return {table: sorted(connection.execute(f"SELECT * FROM {table}").fetchall(), key=repr) for table in TABLES}


def _ids(connection: sqlite3.Connection, sql: str) -> list[str]:
    return [row[0] for row in connection.execute(sql)]


def _entity(id: str, kind: str, project: str = "p1") -> str:
    return f"INSERT INTO entities (id, kind, project_id) VALUES ('{id}', '{kind}', '{project}')"


def _card(id: str, parent: str | None = None, status: str = "todo") -> str:
    parent_sql = f"'{parent}'" if parent else "NULL"
    return (f"INSERT INTO cards (id, title, status, parent_id, created_at, updated_at) "
            f"VALUES ('{id}', 't', '{status}', {parent_sql}, 'now', 'now')")


def _issue(id: str) -> str:
    return f"INSERT INTO issues (id, title, status, created_at, updated_at) VALUES ('{id}', 'i', 'open', 'now', 'now')"


def _document(id: str, stem: str, project: str = "p1") -> str:
    return (f"INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
            f"VALUES ('{id}', '{project}', 'T', 'docs/{id}.md', '{stem}', 'h', 'now', 'now')")


def _run(connection: sqlite3.Connection, *statements: str) -> None:
    for statement in statements:
        connection.execute(statement)
    connection.commit()


def test_the_store_holds_exactly_the_tables_indexes_and_triggers_of_the_schema(store, reference):
    assert _objects(store) == _objects(reference)


@pytest.mark.parametrize("table", TABLES)
def test_each_table_has_the_columns_keys_and_indexes_of_the_schema(store, reference, table):
    assert _shape(store, table) == _shape(reference, table)


@pytest.mark.parametrize("given, refused, match", [
    pytest.param((_entity("c1", "card"),), _card("c1", status="blocked"), "CHECK",
                 id="a card status outside the list is refused (brd test_db.py:261)"),
    pytest.param((), _entity("x", "epic"), "CHECK", id="an entity kind outside card, issue, document is refused"),
    pytest.param((), "INSERT INTO projects (id, name, root_path, created_at) VALUES ('p3', 'x', '/p1', 'now')", "UNIQUE",
                 id="a second project at a root is refused"),
    pytest.param((), "INSERT INTO projects (id, name, root_path, created_at) VALUES ('p1', 'x', '/p3', 'now')", "UNIQUE",
                 id="a duplicate project id is refused (brd test_db.py:285)"),
    pytest.param((), "INSERT INTO projects (id, name, root_path, created_at) VALUES (NULL, 'x', '/p3', 'now')", "NOT NULL",
                 id="a project without an id is refused (brd test_db.py:285)"),
    pytest.param((_entity("c1", "card"),), _card("c1", parent="ghost"), "FOREIGN KEY",
                 id="a card parent that does not exist fails on the foreign key (brd test_db.py:312)"),
    pytest.param((_entity("c1", "card"), _card("c1")), "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('ghost', 'c1')",
                 "FOREIGN KEY", id="a blocked_by edge from an unknown id is refused (brd test_db.py:318)"),
    pytest.param((_entity("c1", "card"), _card("c1")),
                 "INSERT INTO refs (src_id, dst_id, origin) VALUES ('ghost', 'c1', 'explicit')", "FOREIGN KEY",
                 id="a ref from an unknown id is refused (brd test_db.py:318)"),
    pytest.param((_entity("c1", "card"), _card("c1"), _entity("c2", "card"), _card("c2"),
                  "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('c1', 'c2')"),
                 "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('c1', 'c2')", "UNIQUE",
                 id="a duplicate blocked_by edge is refused (brd test_db.py:334)"),
    pytest.param((), _card("c"), "FOREIGN KEY", id="a card row without its entity is refused (brd test_db.py:772)"),
    pytest.param((), _issue("i"), "FOREIGN KEY", id="an issue row without its entity is refused (brd test_db.py:772)"),
    pytest.param((), _document("d", "d"), "same project", id="a document row without its entity is refused (brd test_db.py:772)"),
    pytest.param((_entity("d1", "document"), _document("d1", "a"), _entity("d3", "document")), _document("d3", "a"), "UNIQUE",
                 id="a document stem is unique in its project (brd test_db.py:793)"),
    pytest.param((_entity("d1", "document"), _document("d1", "a"), _entity("d4", "document")), _document("d4", "A"), "UNIQUE",
                 id="a document stem is unique in its project whatever its case (brd test_db.py:793)"),
    pytest.param((_entity("d", "document"),), _document("d", "d", project="p2"), "same project",
                 id="a document in another project than its entity is refused on insert (brd test_db.py:838)"),
    pytest.param((_entity("ok", "document"), _document("ok", "fine")), "UPDATE documents SET project_id = 'p2' WHERE id = 'ok'",
                 "same project", id="a document moved to another project than its entity is refused (brd test_db.py:838)"),
    pytest.param((_entity("foreign", "card", "p2"), _card("foreign"), _entity("child", "card")), _card("child", parent="foreign"),
                 "same project", id="a card parent in another project is refused on insert (brd test_db.py:856)"),
    pytest.param((_entity("foreign", "card", "p2"), _card("foreign"), _entity("home", "card"), _card("home")),
                 "UPDATE cards SET parent_id = 'foreign' WHERE id = 'home'", "same project",
                 id="a card parent in another project is refused on update (brd test_db.py:856)"),
    pytest.param((_entity("orphan", "card"), _entity("kid", "card")), _card("kid", parent="orphan"), "FOREIGN KEY",
                 id="a parent that is not a card fails on the foreign key (brd test_db.py:856)"),
])
def test_the_store_refuses(store, given, refused, match):
    _run(store, *given)
    before = _rows(store)
    with pytest.raises(sqlite3.IntegrityError, match=match):
        store.execute(refused)
    store.rollback()
    assert _rows(store) == before


@pytest.mark.parametrize("given", [
    pytest.param((_entity("c1", "card"), _card("c1"), "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('c1', 'ghost')",
                  "INSERT INTO refs (src_id, dst_id, origin) VALUES ('c1', 'ghost', 'explicit')"),
                 id="edge targets accept unknown ids (brd test_db.py:318)"),
    pytest.param((_entity("d1", "document"), _document("d1", "a"), _entity("d2", "document", "p2"), _document("d2", "a", "p2")),
                 id="one stem may be used once in each project (brd test_db.py:793)"),
    pytest.param((_entity("home", "card"), _card("home"), _entity("kid", "card"), _card("kid", parent="home")),
                 id="a card parent in the same project is accepted (brd test_db.py:856)"),
])
def test_the_store_accepts(store, given):
    _run(store, *given)
    assert sum(len(rows) for rows in _rows(store).values()) == len(given) + 3


def test_deleting_a_project_row_cascades_and_keeps_edges_from_other_projects(store):
    for n, project in (("1", "p1"), ("2", "p2")):
        _run(store, _entity(f"c{n}", "card", project), _card(f"c{n}"), _entity(f"i{n}", "issue", project), _issue(f"i{n}"),
             _entity(f"d{n}", "document", project), _document(f"d{n}", f"notes{n}", project),
             f"INSERT INTO comments (id, entity_id, author, body, created_at) VALUES ('k{n}', 'c{n}', 'me', 'hi', 'now')",
             f"INSERT INTO tags (entity_id, tag) VALUES ('d{n}', 'design')")
    _run(store, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('c2', 'c1')", "DELETE FROM projects WHERE id = 'p1'")
    assert [_ids(store, f"SELECT {column} FROM {table} ORDER BY 1") for table, column in (
        ("entities", "id"), ("cards", "id"), ("issues", "id"), ("documents", "id"), ("comments", "id"), ("tags", "entity_id"),
        ("blocked_by", "blocks_on_id"),
    )] == [["c2", "d2", "i2"], ["c2"], ["i2"], ["d2"], ["k2"], ["d2"], ["c1"]]


def _error(result) -> dict:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (1, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"], list(document["error"])) == (["ok", "error"], False, ["type", "message"])
    return document["error"]


@pytest.fixture
def moved(client, settings, tmp_path: Path, monkeypatch) -> dict:
    old = tmp_path / "old"
    old.mkdir()
    monkeypatch.chdir(old)
    project = _data(client(["init"]))
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("INSERT INTO entities (id, kind, project_id) VALUES ('c1', 'card', ?)", (project["id"],))
        connection.execute("INSERT INTO cards (id, title, status, created_at, updated_at) VALUES ('c1', 't', 'todo', 'now', 'now')")
        connection.commit()
    finally:
        connection.close()
    new = tmp_path / "new"
    old.rename(new)
    monkeypatch.chdir(new)
    return project


def test_relink_by_old_root_moves_the_project_and_keeps_what_it_owns(client, settings, tmp_path: Path, moved: dict):
    relinked = _data(client(["init", "--relink", str(tmp_path / "old")]))
    assert relinked == {**moved, "root_path": str(tmp_path / "new")}
    assert (_data(client(["projects"])), _query(settings, "SELECT project_id FROM entities")) == ([relinked], [(moved["id"],)])


def test_relink_by_id_with_a_name_moves_and_renames(client, tmp_path: Path, moved: dict):
    relinked = _data(client(["init", "--relink", moved["id"], "--name", "renamed"]))
    assert relinked == {**moved, "root_path": str(tmp_path / "new"), "name": "renamed"}
    assert _data(client(["projects"])) == [relinked]


def test_relink_by_a_relative_old_root_moves_the_project(client, tmp_path: Path, moved: dict):
    assert _data(client(["init", "--relink", "../old"])) == {**moved, "root_path": str(tmp_path / "new")}


def test_relink_of_an_unknown_reference_is_not_found_and_changes_nothing(client, moved: dict):
    unknown = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
    error = _error(client(["init", "--relink", unknown]))
    assert (error["type"], unknown in error["message"], "unlit projects" in error["message"]) == ("ProjectNotFoundError", True, True)
    assert _data(client(["projects"])) == [moved]


def test_relink_onto_another_projects_root_is_refused_and_the_store_stays_writable(client, tmp_path: Path, monkeypatch):
    for folder in ("a", "b", "c"):
        (tmp_path / folder).mkdir()
    monkeypatch.chdir(tmp_path / "a")
    a = _data(client(["init"]))
    monkeypatch.chdir(tmp_path / "b")
    b = _data(client(["init"]))
    error = _error(client(["init", "--relink", a["id"]]))
    assert (error["type"], [part in error["message"] for part in (b["root_path"], b["name"], b["id"])]) == (
        "ProjectAlreadyExistsError", [True, True, True])
    assert _data(client(["projects"])) == [a, b]
    monkeypatch.chdir(tmp_path / "c")
    assert _data(client(["init"]))["root_path"] == str(tmp_path / "c")


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_relink_pretty_is_text_holding_the_new_root(client, tmp_path: Path, moved: dict, flag):
    result = client(["init", "--relink", str(tmp_path / "old"), flag])
    assert (result.exit_code, result.stdout.startswith("{'id': '"), str(tmp_path / "new") in result.stdout) == (0, True, True)


def test_relink_pretty_of_an_unknown_reference_is_the_error_line(client, moved: dict):
    result = client(["init", "--relink", "nowhere", "--pretty"])
    shown = "Error (ProjectNotFoundError): no project with id or root path nowhere; see `unlit projects`\n"
    assert (result.exit_code, result.stdout) == (1, shown)


def test_relink_without_a_value_is_a_usage_error(client, repo: Path):
    assert client(["init", "--relink"]).exit_code == 2


def test_init_help_mentions_relink(client):
    result = client(["init", "--help"])
    assert (result.exit_code, "--relink" in re.sub(r"\x1b\[[0-9;]*m", "", result.output)) == (0, True)


def test_relink_by_id_twice_answers_the_same_project(client, moved: dict):
    first = _data(client(["init", "--relink", moved["id"]]))
    assert (_data(client(["init", "--relink", moved["id"]])), _data(client(["projects"]))) == (first, [first])


def test_relink_with_an_empty_name_keeps_the_name(client, moved: dict):
    assert _data(client(["init", "--relink", moved["id"], "--name", ""]))["name"] == "old"


def test_after_a_relink_the_old_folder_registers_as_a_new_project(client, tmp_path: Path, monkeypatch, moved: dict):
    relinked = _data(client(["init", "--relink", moved["id"]]))
    (tmp_path / "old").mkdir()
    monkeypatch.chdir(tmp_path / "old")
    fresh = _data(client(["init"]))
    assert (fresh["id"] != moved["id"], fresh["root_path"], _data(client(["projects"]))) == (True, str(tmp_path / "old"), [relinked, fresh])


def test_forget_at_the_root_forgets_the_project_and_its_row(client, settings, repo: Path):
    project = _data(client(["init"]))
    forgotten = _data(client(["forget"]))
    assert (forgotten, _data(client(["projects"])), _query(settings, "SELECT * FROM projects"), (repo / ".brd").exists()) == (
        project, [], [], False)


def test_forget_by_root_from_another_folder_forgets_it(client, tmp_path: Path, repo: Path, monkeypatch):
    project = _data(client(["init"]))
    monkeypatch.chdir(tmp_path)
    assert (_data(client(["forget", str(repo)])), _data(client(["projects"]))) == (project, [])


def test_forget_with_nothing_registered_is_not_found_above_the_working_directory(client, repo: Path):
    error = _error(client(["forget"]))
    assert error == {"type": "ProjectNotFoundError",
                     "message": f"no registered project at or above {repo.resolve()}; run `unlit init` there"}


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_forget_pretty_is_text_holding_the_name(client, repo: Path, flag):
    _data(client(["init"]))
    result = client(["forget", flag])
    assert (result.exit_code, result.stdout.startswith("{'id': '"), "myrepo" in result.stdout) == (0, True, True)


def test_forget_by_id_after_the_folder_is_gone_forgets_it(client, tmp_path: Path, repo: Path, monkeypatch):
    project = _data(client(["init"]))
    monkeypatch.chdir(tmp_path)
    repo.rmdir()
    assert (_data(client(["forget", "--project", project["id"]])), _data(client(["projects"]))) == (project, [])


def test_forget_by_an_unknown_id_is_not_found_and_changes_nothing(client, repo: Path):
    project = _data(client(["init"]))
    unknown = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
    error = _error(client(["forget", "--project", unknown]))
    assert (error, _data(client(["projects"]))) == (
        {"type": "ProjectNotFoundError", "message": f"no project with id {unknown}; see `unlit projects`"}, [project])


def test_forget_from_a_subfolder_forgets_the_enclosing_project(client, repo: Path, monkeypatch):
    project = _data(client(["init"]))
    (repo / "sub" / "deeper").mkdir(parents=True)
    monkeypatch.chdir(repo / "sub" / "deeper")
    assert (_data(client(["forget"])), _data(client(["projects"]))) == (project, [])


def test_forget_through_a_symlinked_working_directory_finds_the_real_root(client, tmp_path: Path, repo: Path, monkeypatch):
    project = _data(client(["init"]))
    link = tmp_path / "link"
    link.symlink_to(repo, target_is_directory=True)
    monkeypatch.chdir(link)
    assert _data(client(["forget"])) == project


def test_forget_with_a_path_and_an_id_is_a_usage_error_and_changes_nothing(client, repo: Path):
    project = _data(client(["init"]))
    error = _error(client(["forget", str(repo), "--project", project["id"]]))
    assert (error, _data(client(["projects"]))) == (
        {"type": "UsageError", "message": "give either a path or --project, not both"}, [project])


def test_forget_with_a_path_and_an_id_creates_no_store(client, settings, repo: Path):
    assert (_error(client(["forget", str(repo), "--project", "X"]))["type"], _store(settings).exists()) == ("UsageError", False)


def test_forget_dot_is_not_the_working_directory(client, repo: Path):
    _data(client(["init"]))
    assert _error(client(["forget", "."])) == {"type": "ProjectNotFoundError", "message": "no registered project at ."}


def test_forget_help_mentions_the_project_option(client):
    result = client(["forget", "--help"])
    assert (result.exit_code, "--project" in re.sub(r"\x1b\[[0-9;]*m", "", result.output)) == (0, True)


def _owned_by(connection: sqlite3.Connection, project_id: str, x: str) -> None:
    connection.execute(_entity(f"{x}c", "card", project_id))
    connection.execute(_card(f"{x}c"))
    connection.execute(_entity(f"{x}child", "card", project_id))
    connection.execute(_card(f"{x}child", parent=f"{x}c"))
    connection.execute(_entity(f"{x}i", "issue", project_id))
    connection.execute(_issue(f"{x}i"))
    connection.execute(f"INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('{x}child', '{x}i')")
    connection.execute(f"INSERT INTO comments (id, entity_id, author, body, created_at) VALUES ('{x}k', '{x}c', 'me', 'hi', 'now')")
    connection.execute(f"INSERT INTO tags (entity_id, tag) VALUES ('{x}c', 'design')")
    connection.execute(_entity(f"{x}d", "document", project_id))
    connection.execute(_document(f"{x}d", f"{x}notes", project_id))
    connection.execute(f"INSERT INTO refs (src_id, dst_id, origin) VALUES ('{x}c', '{x}d', 'explicit')")


def test_forget_deletes_only_the_forgotten_projects_rows_and_backups(client, settings, tmp_path: Path, monkeypatch):
    ids = {}
    for name in ("keep", "gone"):
        (tmp_path / name).mkdir()
        monkeypatch.chdir(tmp_path / name)
        ids[name] = _data(client(["init"]))["id"]
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        _owned_by(connection, ids["keep"], "k")
        _owned_by(connection, ids["gone"], "g")
        connection.execute("INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('kc', 'gi')")
        connection.commit()
    finally:
        connection.close()
    docs = settings.data_dir / "docs"
    docs.mkdir()
    (docs / "kd.md").write_text("kept", encoding="utf-8")
    (docs / "gd.md").write_text("gone", encoding="utf-8")
    _data(client(["forget"]))
    assert (sorted(path.name for path in docs.iterdir()), (docs / "kd.md").read_text(encoding="utf-8")) == (["kd.md"], "kept")
    assert _query(settings, "SELECT root_path FROM projects") == [(str(tmp_path / "keep"),)]
    assert [_query(settings, sql) for sql in (
        "SELECT id FROM entities WHERE id LIKE 'g%'", "SELECT id FROM comments WHERE id LIKE 'g%'",
        "SELECT entity_id FROM tags WHERE entity_id LIKE 'g%'", "SELECT card_id FROM blocked_by WHERE card_id LIKE 'g%'",
        "SELECT src_id FROM refs WHERE src_id LIKE 'g%'",
    )] == [[], [], [], [], []]
    assert sorted(_query(settings, "SELECT card_id, blocks_on_id FROM blocked_by")) == [("kc", "gi"), ("kchild", "ki")]


def test_forgetting_a_nested_project_hands_its_folder_back_to_the_outer_one(client, tmp_path: Path, monkeypatch):
    outer, inner = tmp_path / "outer", tmp_path / "outer" / "inner"
    (inner / "x").mkdir(parents=True)
    monkeypatch.chdir(outer)
    first = _data(client(["init"]))
    monkeypatch.chdir(inner)
    second = _data(client(["init"]))
    monkeypatch.chdir(inner / "x")
    assert (_data(client(["forget", str(inner)])), _data(client(["forget"])), _data(client(["projects"]))) == (second, first, [])


def test_forget_twice_is_not_found_the_second_time(client, repo: Path):
    _data(client(["init"]))
    _data(client(["forget"]))
    assert _error(client(["forget"]))["type"] == "ProjectNotFoundError"


def test_forget_of_a_project_whose_backups_are_missing_succeeds(client, settings, repo: Path):
    project = _data(client(["init"]))
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute(_entity("d1", "document", project["id"]))
        connection.execute(_document("d1", "notes", project["id"]))
        connection.commit()
    finally:
        connection.close()
    assert (_data(client(["forget"])), (settings.data_dir / "docs").exists(), _query(settings, "SELECT id FROM entities")) == (
        project, False, [])


def _last(result) -> dict:
    return json.loads(result.stdout.splitlines()[-1])


def test_purge_declined_exits_1_and_keeps_the_projects(client, repo: Path):
    project = _data(client(["init"]))
    result = client(["purge"], input="n\n")
    assert (result.exit_code, _last(result), _data(client(["projects"]))) == (
        1, {"ok": False, "error": {"type": "Aborted", "message": "Purge cancelled."}}, [project])


def test_purge_confirmed_removes_the_data_folder(client, settings, repo: Path):
    _data(client(["init"]))
    result = client(["purge"], input="y\n")
    assert (result.exit_code, _last(result), settings.data_dir.exists()) == (0, {"ok": True, "data": {"projects_removed": 1}}, False)


def test_purge_with_yes_asks_nothing_and_removes_the_data_folder(client, settings, repo: Path):
    _data(client(["init"]))
    (settings.data_dir / "docs").mkdir()
    (settings.data_dir / "docs" / "d1.md").write_text("backup", encoding="utf-8")
    assert (_data(client(["purge", "--yes"])), settings.data_dir.exists()) == ({"projects_removed": 1}, False)


def test_purge_with_no_data_folder_answers_zero_and_creates_nothing(client, settings, repo: Path):
    assert (_data(client(["purge", "--yes"])), settings.data_dir.exists()) == ({"projects_removed": 0}, False)


def test_purge_of_a_store_that_is_not_sqlite_answers_zero_and_removes_it(client, settings, repo: Path):
    settings.data_dir.mkdir(parents=True)
    _store(settings).write_bytes(b"this is not a database\n" * 64)
    assert (_data(client(["purge", "--yes"])), settings.data_dir.exists()) == ({"projects_removed": 0}, False)


def test_purge_of_a_store_behind_the_newest_version_counts_zero_and_does_not_migrate_it(client, settings, repo: Path):
    settings.data_dir.mkdir(parents=True)
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("CREATE TABLE projects (id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL, root_path TEXT NOT NULL UNIQUE, "
                           "created_at TEXT NOT NULL)")
        connection.execute("INSERT INTO projects (id, name, root_path, created_at) VALUES ('p1', 'one', '/p1', 'now')")
        connection.commit()
    finally:
        connection.close()
    result = client(["purge"], input="n\n")
    assert (result.exit_code, "Delete all unlit data for 0 project(s)?" in result.stdout, _query(settings, "PRAGMA user_version")) == (
        1, True, [(0,)])


def test_purge_with_yes_pretty_is_the_python_text(client, repo: Path):
    _data(client(["init"]))
    result = client(["purge", "--yes", "--pretty"])
    assert (result.exit_code, result.stdout) == (0, "{'projects_removed': 1}\n")


def test_purge_twice_answers_zero_the_second_time_and_leaves_no_folder(client, settings, repo: Path):
    _data(client(["init"]))
    _data(client(["purge", "--yes"]))
    assert (_data(client(["purge", "--yes"])), settings.data_dir.exists()) == ({"projects_removed": 0}, False)


def test_init_after_a_purge_starts_a_fresh_store(client, settings, repo: Path):
    first = _data(client(["init"]))
    _data(client(["purge", "--yes"]))
    second = _data(client(["init"]))
    assert (second["id"] != first["id"], _data(client(["projects"])), _query(settings, "PRAGMA user_version")) == (True, [second], [(1,)])


def test_init_again_keeps_the_cards_of_the_project(client, repo: Path):
    project = _data(client(["init"]))
    card = _data(client(["add", "--title", "Existing card"]))
    again = _data(client(["init"]))
    shown = _data(client(["show", card["id"]]))
    assert (again["id"], shown["id"], shown["title"], shown["project"]["id"]) == (project["id"], card["id"], "Existing card",
                                                                                   project["id"])


@pytest.mark.parametrize("marker", [
    pytest.param("", id="an empty file (brd test_cli_app.py:152)"),
    pytest.param("legacy marker\n", id="a file with a legacy marker's text"),
])
def test_an_empty_brd_file_in_a_subfolder_hides_nothing(client, repo: Path, monkeypatch, marker):
    _data(client(["init"]))
    card = _data(client(["add", "--title", "Root card"]))["id"]
    sub = repo / "sub"
    sub.mkdir()
    (sub / ".brd").write_text(marker, encoding="utf-8")
    monkeypatch.chdir(sub)
    assert [item["id"] for item in _data(client(["list"]))] == [card]


def _tracked_run(monkeypatch, settings: Settings, argv: list[str]) -> list[sqlite3.Connection]:
    opened: list[sqlite3.Connection] = []
    real_connect = sqlite3.connect

    def tracking_connect(*args, **kwargs) -> sqlite3.Connection:
        connection = real_connect(*args, **kwargs)
        opened.append(connection)
        return connection

    monkeypatch.setattr(sqlite3, "connect", tracking_connect)
    monkeypatch.setattr("sys.argv", ["unlit", *argv])
    monkeypatch.setenv("XDG_DATA_HOME", str(settings.data_dir.parent))
    with pytest.raises(SystemExit):
        main()
    monkeypatch.undo()
    return opened


def test_a_refusal_for_an_unregistered_folder_closes_every_connection_it_opened(settings, repo: Path, monkeypatch, capsys):
    opened = _tracked_run(monkeypatch, settings, ["list"])
    assert (json.loads(capsys.readouterr().out)["error"]["type"], len(opened) > 0) == ("ProjectNotFoundError", True)
    for connection in opened:
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            connection.execute("SELECT 1")


def test_a_command_that_succeeds_closes_every_connection_it_opened(client, settings, repo: Path, monkeypatch, capsys):
    _data(client(["init"]))
    opened = _tracked_run(monkeypatch, settings, ["list"])
    assert (json.loads(capsys.readouterr().out)["data"], len(opened) > 0) == ([], True)
    for connection in opened:
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            connection.execute("SELECT 1")


def test_a_command_run_in_process_leaves_no_transaction_open_on_its_connection(client, repo: Path, monkeypatch):
    opened: list[sqlite3.Connection] = []
    real_connect = sqlite3.connect

    def tracking_connect(*args, **kwargs) -> sqlite3.Connection:
        connection = real_connect(*args, **kwargs)
        opened.append(connection)
        return connection

    monkeypatch.setattr(sqlite3, "connect", tracking_connect)
    _data(client(["init"]))
    _data(client(["add", "--title", "A card"]))
    monkeypatch.undo()
    assert (len(opened) > 0, [connection.in_transaction for connection in opened]) == (True, [False] * len(opened))


@pytest.mark.parametrize("reference", [
    pytest.param(lambda old, project: str(old), id="by the old root (brd test_cli.py:123)"),
    pytest.param(lambda old, project: project["id"], id="by the id (brd test_cli.py:133)"),
])
def test_a_relinked_project_lists_its_cards_from_the_new_root(client, tmp_path: Path, monkeypatch, reference):
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    monkeypatch.chdir(old)
    project = _data(client(["init"]))
    _data(client(["add", "--title", "Moved card"]))
    old.rename(new)
    monkeypatch.chdir(new)
    refused = _error(client(["list"]))["type"]
    _data(client(["init", "--relink", reference(old, project)]))
    assert (refused, [card["title"] for card in _data(client(["list"]))]) == ("ProjectNotFoundError", ["Moved card"])


def test_forget_keeps_the_other_projects_board_readable_through_commands(client, settings, tmp_path: Path, monkeypatch):
    ids = {}
    for name in ("keep", "gone"):
        root = tmp_path / name
        root.mkdir()
        monkeypatch.chdir(root)
        _data(client(["init"]))
        (root / "notes.md").write_text(f"{name} notes", encoding="utf-8")
        parent = _data(client(["add", "--title", "Parent"]))["id"]
        child = _data(client(["add", "--title", "Child", "--parent", parent]))["id"]
        issue = _data(client(["issue", "open", "--title", "Q", "--blocks", child]))["id"]
        _data(client(["comment", "add", child, "progress", "--author", "claude"]))
        doc = _data(client(["doc", "add", "notes.md", "--tag", "design"]))["id"]
        ids[name] = {"parent": parent, "child": child, "issue": issue, "doc": doc}
    monkeypatch.chdir(tmp_path / "gone")
    forgotten = _data(client(["forget"]))
    listed = "', '".join(ids["gone"].values())
    columns = [("entities", "id"), ("comments", "entity_id"), ("tags", "entity_id"), ("blocked_by", "card_id"),
               ("blocked_by", "blocks_on_id"), ("refs", "src_id")]
    counts = [_query(settings, f"SELECT COUNT(*) FROM {table} WHERE {column} IN ('{listed}')")[0][0] for table, column in columns]
    gone_backup, kept_backup = (settings.data_dir / "docs" / f"{ids[name]['doc']}.md" for name in ("gone", "keep"))
    assert (forgotten["name"], gone_backup.exists(), kept_backup.read_text(encoding="utf-8"),
            _query(settings, "SELECT root_path FROM projects"), counts) == (
        "gone", False, "keep notes", [(str(tmp_path / "keep"),)], [0] * 6)
    monkeypatch.chdir(tmp_path / "keep")
    kept = ids["keep"]
    assert ({card["id"] for card in _data(client(["list"]))}, _data(client(["show", kept["doc"]]))["tags"],
            len(_data(client(["show", kept["child"]]))["comments"])) == ({kept["parent"], kept["child"]}, ["design"], 1)
