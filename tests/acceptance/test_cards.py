import ast
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID

import pytest

from unlit.bootstrap.settings import Settings

KEYS = ["id", "kind", "title", "description", "status", "parent_id", "created_at", "updated_at", "blocked_by", "blockers",
        "children", "comments", "refs", "referenced_by"]


def _data(result) -> dict:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (0, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"]) == (["ok", "data"], True)
    return document["data"]


def _error(result) -> dict:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (1, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"], list(document["error"])) == (["ok", "error"], False, ["type", "message"])
    return document["error"]


def _cards(settings: Settings) -> list[tuple]:
    connection = sqlite3.connect(settings.data_dir / "unlit.db")
    try:
        return connection.execute("SELECT id, title FROM cards").fetchall()
    finally:
        connection.close()


@pytest.fixture
def home(client, tmp_path: Path, monkeypatch) -> dict:
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


def test_add_creates_a_todo_card_and_answers_its_detail(client, home):
    card = _data(client(["add", "--title", "My card"]))
    assert (list(card), card["kind"], card["title"], card["status"], card["description"], card["parent_id"]) == (
        KEYS, "card", "My card", "todo", None, None)
    assert (str(UUID(card["id"], version=4)), card["created_at"] == card["updated_at"]) == (card["id"], True)
    assert datetime.fromisoformat(card["created_at"]).tzinfo is not None
    assert [card[key] for key in KEYS[8:]] == [[], [], [], [], [], []]


def test_add_stores_the_description(client, home):
    assert _data(client(["add", "--title", "My card", "--description", "the details"]))["description"] == "the details"


def test_add_with_an_unknown_parent_is_refused_and_writes_nothing(client, settings, home):
    assert _error(client(["add", "--title", "Child", "--parent", "nope"])) == {
        "type": "CardNotFoundError", "message": "no card with id nope"}
    assert _cards(settings) == []


def test_add_of_a_child_names_its_parent(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    child = _data(client(["add", "--title", "Child", "--parent", parent["id"]]))
    assert (child["parent_id"], child["children"]) == (parent["id"], [])


def test_add_outside_every_project_is_refused_and_writes_nothing(client, settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["add", "--title", "X"])) == {"type": "ProjectNotFoundError", "message": message}
    assert _cards(settings) == []


def test_add_of_a_parent_of_another_project_is_refused_with_its_owner(client, settings, tmp_path: Path, monkeypatch, home):
    away = tmp_path / "away"
    away.mkdir()
    monkeypatch.chdir(away)
    project = _data(client(["init"]))
    far = _data(client(["add", "--title", "Far"]))
    monkeypatch.chdir(tmp_path / "home")
    error = _error(client(["add", "--title", "t", "--parent", far["id"]]))
    assert error == {"type": "CardNotFoundError",
                     "message": f"no card with id {far['id']} in this project; it belongs to project away ({project['id']})"}
    assert _cards(settings) == [(far["id"], "Far")]


def test_add_through_a_symlink_lands_in_the_project_of_the_real_folder(client, settings, tmp_path: Path, monkeypatch, home):
    link = tmp_path / "link"
    link.symlink_to(tmp_path / "home")
    monkeypatch.chdir(link)
    card = _data(client(["add", "--title", "Linked"]))
    assert _cards(settings) == [(card["id"], "Linked")]


def test_add_in_a_nested_project_refuses_a_parent_of_the_outer_one(client, tmp_path: Path, monkeypatch, home):
    outer = _data(client(["add", "--title", "Outer"]))
    inner = tmp_path / "home" / "inner"
    inner.mkdir()
    monkeypatch.chdir(inner)
    _data(client(["init"]))
    error = _error(client(["add", "--title", "t", "--parent", outer["id"]]))
    assert error["message"] == f"no card with id {outer['id']} in this project; it belongs to project home ({home['id']})"


def test_add_without_a_title_is_a_usage_error(client, home):
    result = client(["add"])
    assert (result.exit_code, result.stdout) == (2, "")


def test_show_of_a_fresh_card_names_its_project(client, home):
    card = _data(client(["add", "--title", "My card"]))
    shown = _data(client(["show", card["id"]]))
    assert (list(shown), shown["status"], shown["children"], shown["blocked_by"]) == ([*KEYS, "project"], "todo", [], [])
    assert shown == {**card, "project": {"id": home["id"], "name": home["name"]}}


def test_show_lists_a_parents_children_and_a_child_names_its_parent(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    child = _data(client(["add", "--title", "Child", "--parent", parent["id"]]))
    shown_parent = _data(client(["show", parent["id"]]))
    shown_child = _data(client(["show", child["id"]]))
    assert (shown_parent["children"], shown_child["parent_id"], shown_child["children"]) == ([child["id"]], parent["id"], [])


def test_show_of_an_unknown_id_is_refused(client, home):
    assert _error(client(["show", "nope"])) == {"type": "CardNotFoundError", "message": "no card, issue, or document with id nope"}


def test_show_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "My card"]))
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["show", card["id"]])) == {"type": "ProjectNotFoundError", "message": message}


def test_show_answers_a_card_of_any_project_with_its_owner(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))
    away = tmp_path / "away"
    away.mkdir()
    monkeypatch.chdir(away)
    project = _data(client(["init"]))
    far = _data(client(["add", "--title", "Far"]))
    monkeypatch.chdir(tmp_path / "home")
    owners = (_data(client(["show", far["id"]]))["project"], _data(client(["show", mine["id"]]))["project"])
    assert owners == ({"id": project["id"], "name": "away"}, {"id": home["id"], "name": "home"})


def test_show_from_a_subfolder_answers_the_card_added_there_with_its_project(client, tmp_path: Path, monkeypatch, home):
    sub = tmp_path / "home" / "src" / "deep"
    sub.mkdir(parents=True)
    monkeypatch.chdir(sub)
    card = _data(client(["add", "--title", "Deep"]))
    assert _data(client(["show", card["id"]]))["project"] == {"id": home["id"], "name": "home"}


def test_a_title_and_description_come_back_from_the_store_exactly_as_given(client, home):
    title = 'say "hi" \\ café ✓'
    card = _data(client(["add", "--title", title, "--description", "line one\nline two"]))
    empty = _data(client(["add", "--title", "", "--description", ""]))
    shown = (_data(client(["show", card["id"]])), _data(client(["show", empty["id"]])))
    assert [(item["title"], item["description"]) for item in shown] == [(title, "line one\nline two"), ("", "")]


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


def test_list_answers_every_card_oldest_first_with_no_project_key(client, home):
    first = _data(client(["add", "--title", "First"]))
    second = _data(client(["add", "--title", "Second"]))
    listed = _data(client(["list"]))
    assert ([item["id"] for item in listed], [list(item) for item in listed]) == ([first["id"], second["id"]], [KEYS, KEYS])
    assert listed == [first, second]


def test_list_shows_children_and_filters_by_parent(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    child = _data(client(["add", "--title", "Child", "--parent", parent["id"]]))
    listed = _data(client(["list"]))
    assert ([item["id"] for item in listed], listed[0]["children"]) == ([parent["id"], child["id"]], [child["id"]])
    assert [item["id"] for item in _data(client(["list", "--parent", parent["id"]]))] == [child["id"]]


def test_list_filters_by_stored_status(client, home):
    cards = [_data(client(["add", "--title", title]))["id"] for title in ("A", "B")]
    assert ([item["id"] for item in _data(client(["list", "--status", "todo"]))], _data(client(["list", "--status", "done"]))) == (
        cards, [])


@pytest.mark.parametrize("args", [
    pytest.param(["list", "--status", "blocked"], id="blocked is never stored"),
    pytest.param(["list", "--status", "bogus"], id="an unknown status is not refused"),
    pytest.param(["list", "--parent", "nope"], id="an unknown parent is not refused"),
    pytest.param(["list", "--parent", ""], id="an empty parent matches no card"),
])
def test_list_with_a_filter_nothing_matches_answers_an_empty_list(client, home, args):
    _data(client(["add", "--title", "A"]))
    assert _data(client(args)) == []


def test_list_answers_only_the_current_projects_cards(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))
    monkeypatch.chdir(tmp_path / "home")
    answers = [_data(client(args)) for args in (["list"], ["list", "--status", "todo"], ["list", "--parent", far["id"]])]
    assert answers == [[mine], [mine], []]


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:136)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:178)"),
])
def test_list_never_leaks_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    parent = _data(client(["add", "--title", "Home parent"]))
    _data(client(["add", "--title", "Home child", "--parent", parent["id"]]))
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))
    far_child = _data(client(["add", "--title", "AWAY-MARKER child", "--parent", far["id"]]))
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    outputs = [client(args).stdout for args in (["list"], ["list", "--status", "todo"], ["list", "--parent", parent["id"]])]
    assert [[parent["id"] in out, far["id"] in out, far_child["id"] in out, "AWAY-MARKER" in out]
            for out in outputs] == [[True, False, False, False]] * 3
    assert _data(client(["list", "--parent", far["id"]])) == []


def test_list_in_a_nested_project_leaves_out_the_outer_projects_cards(client, tmp_path: Path, monkeypatch, home):
    _data(client(["add", "--title", "Outer"]))
    _project(client, tmp_path / "home" / "inner", monkeypatch)
    inner = _data(client(["add", "--title", "Inner"]))
    assert _data(client(["list"])) == [inner]


def test_list_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    _data(client(["add", "--title", "A"]))
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["list"])) == {"type": "ProjectNotFoundError", "message": message}


def test_update_writes_the_title_and_keeps_the_creation_time(client, home):
    card = _data(client(["add", "--title", "Old"]))
    updated = _data(client(["update", card["id"], "--title", "New"]))
    assert (list(updated), updated["title"], updated["created_at"]) == (KEYS, "New", card["created_at"])
    assert datetime.fromisoformat(updated["updated_at"]) >= datetime.fromisoformat(updated["created_at"])
    assert _data(client(["show", card["id"]]))["title"] == "New"


def test_a_status_written_by_update_is_what_list_filters_on(client, home):
    card = _data(client(["add", "--title", "A"]))
    _data(client(["add", "--title", "B"]))
    _data(client(["update", card["id"], "--status", "done"]))
    assert [item["id"] for item in _data(client(["list", "--status", "done"]))] == [card["id"]]


@pytest.mark.parametrize("status, message", [
    pytest.param("blocked", "status cannot be set to 'blocked' directly; it is derived", id="blocked (brd test_cli.py:521)"),
    pytest.param("cancelled", "invalid card status 'cancelled'; use one of todo, in_progress, done, merged, canceled, archived",
                 id="a misspelt status"),
])
def test_update_refuses_a_status_that_cannot_be_stored_and_writes_nothing(client, home, status, message):
    card = _data(client(["add", "--title", "A"]))
    assert _error(client(["update", card["id"], "--title", "x", "--status", status])) == {
        "type": "InvalidStatusError", "message": message}
    assert _data(client(["show", card["id"]])) == {**card, "project": {"id": home["id"], "name": "home"}}


def test_update_reparents_and_clears_the_parent(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    card = _data(client(["add", "--title", "Card"]))
    assert _data(client(["update", card["id"], "--parent", parent["id"]]))["parent_id"] == parent["id"]
    assert _data(client(["show", parent["id"]]))["children"] == [card["id"]]
    assert _data(client(["update", card["id"], "--clear-parent"]))["parent_id"] is None
    assert _data(client(["show", parent["id"]]))["children"] == []
    _data(client(["update", card["id"], "--parent", parent["id"]]))
    assert _data(client(["update", card["id"], "--parent", parent["id"], "--clear-parent"]))["parent_id"] is None


def test_a_reparented_card_leaves_its_old_parent(client, home):
    old = _data(client(["add", "--title", "Old parent"]))
    new = _data(client(["add", "--title", "New parent"]))
    card = _data(client(["add", "--title", "Card", "--parent", old["id"]]))
    _data(client(["update", card["id"], "--parent", new["id"]]))
    answers = (_data(client(["show", old["id"]]))["children"], _data(client(["list", "--parent", old["id"]])),
               [item["id"] for item in _data(client(["list", "--parent", new["id"]]))])
    assert answers == ([], [], [card["id"]])


def test_an_updated_card_keeps_its_place_in_the_list(client, home):
    first = _data(client(["add", "--title", "First"]))
    second = _data(client(["add", "--title", "Second"]))
    _data(client(["update", first["id"], "--title", "First, edited"]))
    assert [item["id"] for item in _data(client(["list"]))] == [first["id"], second["id"]]


def test_update_refuses_a_parent_that_closes_a_loop(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    child = _data(client(["add", "--title", "Child", "--parent", parent["id"]]))
    errors = (_error(client(["update", parent["id"], "--parent", child["id"]])),
              _error(client(["update", parent["id"], "--parent", parent["id"]])))
    assert errors == (
        {"type": "CycleError", "message": f"setting {parent['id']}'s parent to {child['id']} would create a cycle"},
        {"type": "CycleError", "message": f"setting {parent['id']}'s parent to {parent['id']} would create a cycle"},
    )
    assert _data(client(["show", parent["id"]]))["parent_id"] is None


def test_update_refuses_an_unknown_card_or_parent(client, home):
    card = _data(client(["add", "--title", "A"]))
    errors = (_error(client(["update", "nope", "--title", "x"])), _error(client(["update", card["id"], "--parent", "nope"])))
    assert errors == ({"type": "CardNotFoundError", "message": "no card with id nope"},) * 2


def test_update_refuses_a_card_or_a_parent_of_another_project_and_writes_nothing(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))
    project = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))
    monkeypatch.chdir(tmp_path / "home")
    errors = (_error(client(["update", far["id"], "--title", "x"])), _error(client(["update", mine["id"], "--parent", far["id"]])))
    assert [error["type"] for error in errors] == ["CardNotFoundError"] * 2
    assert [f"belongs to project away ({project['id']})" in error["message"] for error in errors] == [True, True]
    shown = (_data(client(["show", far["id"]])), _data(client(["show", mine["id"]])))
    assert shown == ({**far, "project": {"id": project["id"], "name": "away"}}, {**mine, "project": {"id": home["id"], "name": "home"}})


def test_update_in_a_nested_project_refuses_a_card_of_the_outer_one(client, tmp_path: Path, monkeypatch, home):
    outer = _data(client(["add", "--title", "Outer"]))
    _project(client, tmp_path / "home" / "inner", monkeypatch)
    error = _error(client(["update", outer["id"], "--title", "x"]))
    assert error["message"] == f"no card with id {outer['id']} in this project; it belongs to project home ({home['id']})"


def test_update_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "A"]))
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["update", card["id"], "--title", "X"])) == {"type": "ProjectNotFoundError", "message": message}


def test_update_without_an_id_is_a_usage_error(client, home):
    result = client(["update"])
    assert (result.exit_code, result.stdout) == (2, "")


def _sql(settings: Settings, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(settings.data_dir / "unlit.db")
    try:
        rows = connection.execute(sql, parameters).fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


def test_delete_answers_the_deleted_id_and_the_card_is_gone(client, settings, home):
    card = _data(client(["add", "--title", "A"]))
    assert _data(client(["delete", card["id"]])) == {"deleted": [card["id"]]}
    assert _error(client(["show", card["id"]])) == {
        "type": "CardNotFoundError", "message": f"no card, issue, or document with id {card['id']}"}
    assert _cards(settings) == []


def test_delete_of_an_unknown_id_is_refused(client, home):
    assert _error(client(["delete", "nope"])) == {"type": "CardNotFoundError", "message": "no card, issue, or document with id nope"}


def test_delete_of_a_card_with_children_needs_cascade_and_deletes_nothing(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))
    child = _data(client(["add", "--title", "C", "--parent", parent["id"]]))
    assert _error(client(["delete", parent["id"]])) == {
        "type": "CardHasChildrenError", "message": f"card {parent['id']} has children; use --cascade to delete them too"}
    assert sorted(_cards(settings)) == sorted([(parent["id"], "P"), (child["id"], "C")])


def test_delete_with_cascade_deletes_the_subtree_children_first(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    first = _data(client(["add", "--title", "A", "--parent", parent]))["id"]
    second = _data(client(["add", "--title", "B", "--parent", parent]))["id"]
    grandchild = _data(client(["add", "--title", "G", "--parent", first]))["id"]
    assert _data(client(["delete", parent, "--cascade"])) == {"deleted": [grandchild, first, second, parent]}
    assert _cards(settings) == []
    assert [_error(client(["show", card_id]))["type"] for card_id in (grandchild, first, second, parent)] == [
        "CardNotFoundError"] * 4


def test_delete_of_a_leaf_with_cascade_deletes_just_it(client, home):
    card = _data(client(["add", "--title", "A"]))
    assert _data(client(["delete", card["id"], "--cascade"])) == {"deleted": [card["id"]]}


def test_delete_removes_the_edges_pointing_at_the_deleted_cards_and_keeps_the_others(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    child = _data(client(["add", "--title", "K", "--parent", parent]))["id"]
    other = _data(client(["add", "--title", "O"]))["id"]
    unrelated = _data(client(["add", "--title", "U"]))["id"]
    _sql(settings, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?), (?, ?)", other, child, other, unrelated)
    _sql(settings, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')", other, parent)
    assert _data(client(["delete", parent, "--cascade"])) == {"deleted": [child, parent]}
    edges = (_sql(settings, "SELECT card_id, blocks_on_id FROM blocked_by"), _sql(settings, "SELECT src_id, dst_id FROM refs"))
    assert edges == ([(other, unrelated)], [])
    assert sorted(_cards(settings)) == sorted([(other, "O"), (unrelated, "U")])


def test_delete_refuses_a_card_of_another_project_with_or_without_cascade(client, tmp_path: Path, monkeypatch, home):
    _data(client(["add", "--title", "Mine"]))
    project = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))
    far_child = _data(client(["add", "--title", "Far child", "--parent", far["id"]]))
    monkeypatch.chdir(tmp_path / "home")
    errors = (_error(client(["delete", far["id"]])), _error(client(["delete", far["id"], "--cascade"])))
    assert [error["type"] for error in errors] == ["CardNotFoundError"] * 2
    assert [f"belongs to project away ({project['id']})" in error["message"] for error in errors] == [True, True]
    assert [_data(client(["show", card["id"]]))["id"] for card in (far, far_child)] == [far["id"], far_child["id"]]


def test_delete_in_a_nested_project_refuses_a_card_of_the_outer_one(client, settings, tmp_path: Path, monkeypatch, home):
    outer = _data(client(["add", "--title", "Outer"]))
    _project(client, tmp_path / "home" / "inner", monkeypatch)
    assert _error(client(["delete", outer["id"]])) == {
        "type": "CardNotFoundError",
        "message": f"no card with id {outer['id']} in this project; it belongs to project home ({home['id']})"}
    assert _cards(settings) == [(outer["id"], "Outer")]


def test_delete_from_a_subfolder_deletes_the_projects_card(client, settings, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "A"]))
    sub = tmp_path / "home" / "src"
    sub.mkdir()
    monkeypatch.chdir(sub)
    assert _data(client(["delete", card["id"]])) == {"deleted": [card["id"]]}
    assert _cards(settings) == []


def test_delete_outside_every_project_is_refused_and_deletes_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "A"]))
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["delete", card["id"]])) == {"type": "ProjectNotFoundError", "message": message}
    assert _cards(settings) == [(card["id"], "A")]


def test_delete_without_an_id_is_a_usage_error(client, home):
    result = client(["delete"])
    assert (result.exit_code, result.stdout) == (2, "")


NEVER = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
SEEDED = "2026-01-02T03:04:05+00:00"
NOT_FOUND = {"id": NEVER, "kind": None, "project": None, "title": None, "status": "not-found", "released": False}


def _block_by_sql(settings: Settings, card_id: str, *blocker_ids: str) -> None:
    for blocker_id in blocker_ids:
        _sql(settings, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", card_id, blocker_id)


def _issue_by_sql(settings: Settings, project_id: str, status: str) -> str:
    issue_id = "91919191-9191-4919-8919-919191919191"
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", issue_id, project_id)
    _sql(settings, "INSERT INTO issues (id, title, status, created_at, updated_at) VALUES (?, 'An issue', ?, ?, ?)",
         issue_id, status, SEEDED, SEEDED)
    return issue_id


def _document_by_sql(settings: Settings, project_id: str) -> str:
    document_id = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", document_id, project_id)
    _sql(settings, "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                   "VALUES (?, ?, 'Notes', 'docs/notes.md', 'notes', 'h', ?, ?)", document_id, project_id, SEEDED, SEEDED)
    return document_id


def test_a_card_blocked_by_an_id_never_stored_reads_blocked_with_the_not_found_entry(client, settings, home):
    card = _data(client(["add", "--title", "Mine"]))["id"]
    _block_by_sql(settings, card, NEVER)
    shown = _data(client(["show", card]))
    assert (shown["status"], shown["blocked_by"], shown["blockers"]) == ("blocked", [NEVER], [NOT_FOUND])
    listed = [(item["id"], item["status"], item["blockers"]) for item in _data(client(["list"]))]
    assert listed == [(card, "blocked", [NOT_FOUND])]


def test_list_filters_on_the_stored_status_and_shows_the_derived_one(client, settings, home):
    card = _data(client(["add", "--title", "Mine"]))["id"]
    _block_by_sql(settings, card, NEVER)
    todo = [(item["id"], item["status"]) for item in _data(client(["list", "--status", "todo"]))]
    assert (todo, _data(client(["list", "--status", "blocked"]))) == ([(card, "blocked")], [])


def test_blockers_are_ascending_by_id_whatever_order_they_were_stored_in(client, settings, home):
    card, *others = [_data(client(["add", "--title", title]))["id"] for title in ("X", "A", "B")]
    _block_by_sql(settings, card, *sorted(others, reverse=True))
    answers = [_data(client(["show", card])), _data(client(["list"]))[0], _data(client(["update", card, "--title", "Y"]))]
    assert [(answer["blocked_by"], [entry["id"] for entry in answer["blockers"]]) for answer in answers] == [
        (sorted(others), sorted(others))] * 3


def test_an_issue_of_another_project_blocks_while_open(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    monkeypatch.chdir(tmp_path / "home")
    issue = _issue_by_sql(settings, away["id"], "open")
    _block_by_sql(settings, mine, issue)
    entry = {"id": issue, "kind": "issue", "project": {"id": away["id"], "name": "away"}, "title": "An issue", "status": "open",
             "released": False}
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blockers"]) == ("blocked", [entry])
    _sql(settings, "UPDATE issues SET status = 'closed' WHERE id = ?", issue)
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blockers"]) == ("todo", [{**entry, "status": "closed", "released": True}])


def test_a_stored_edge_to_a_document_shows_it_and_never_blocks(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    monkeypatch.chdir(tmp_path / "home")
    document = _document_by_sql(settings, away["id"])
    _block_by_sql(settings, mine, document)
    shown = _data(client(["show", mine]))
    entry = {"id": document, "kind": "document", "project": {"id": away["id"], "name": "away"}, "title": "Notes", "status": None,
             "released": True}
    assert (shown["status"], shown["blockers"]) == ("todo", [entry])


def test_a_blocker_whose_project_is_forgotten_reads_not_found_and_blocks(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["add", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _block_by_sql(settings, mine, theirs)
    assert _data(client(["show", mine]))["blockers"][0]["project"] == {"id": away["id"], "name": "away"}
    _data(client(["forget", "--project", away["id"]]))
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blocked_by"], shown["blockers"]) == ("blocked", [theirs], [{**NOT_FOUND, "id": theirs}])
    assert [(item["id"], item["status"]) for item in _data(client(["list"]))] == [(mine, "blocked")]


def test_a_child_of_a_blocked_parent_reads_blocked_and_update_answers_the_derived_status(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    _block_by_sql(settings, parent, NEVER)
    child = _data(client(["add", "--title", "K", "--parent", parent]))
    assert (child["status"], child["blockers"]) == ("blocked", [])
    answers = [_data(client(["update", parent, "--status", status]))["status"] for status in ("todo", "done")]
    assert (answers, _data(client(["show", child["id"]]))["status"]) == (["blocked", "done"], "todo")


def test_add_blocked_by_a_card_answers_it_blocked_with_the_full_entry(client, home):
    blocker = _data(client(["add", "--title", "B"]))["id"]
    card = _data(client(["add", "--title", "A", "--blocked-by", blocker]))
    entry = {"id": blocker, "kind": "card", "project": {"id": home["id"], "name": "home"}, "title": "B", "status": "todo",
             "released": False}
    assert (list(card), card["status"], card["blocked_by"], card["blockers"]) == (KEYS, "blocked", [blocker], [entry])


def test_add_blocked_by_an_unknown_id_is_refused_and_stores_nothing(client, settings, home):
    assert _error(client(["add", "--title", "A", "--blocked-by", "nope"])) == {
        "type": "CardNotFoundError", "message": "no card or issue with id nope"}
    assert _cards(settings) == []


def test_block_then_unblock_round_trips_and_never_stamps_the_card(client, home):
    blocker = _data(client(["add", "--title", "B"]))["id"]
    card = _data(client(["add", "--title", "A"]))
    blocked = _data(client(["block", card["id"], "--by", blocker]))
    assert (list(blocked), blocked["status"], blocked["blocked_by"]) == (KEYS, "blocked", [blocker])
    assert _data(client(["show", card["id"]]))["status"] == "blocked"
    unblocked = _data(client(["unblock", card["id"], "--by", blocker]))
    shown = _data(client(["show", card["id"]]))
    assert (unblocked["status"], shown["status"], shown["blocked_by"]) == ("todo", "todo", [])
    assert [answer["updated_at"] for answer in (blocked, unblocked, shown)] == [card["updated_at"]] * 3


def test_block_refuses_a_cycle_and_a_card_blocking_itself(client, home):
    first = _data(client(["add", "--title", "A"]))["id"]
    second = _data(client(["add", "--title", "B"]))["id"]
    _data(client(["block", first, "--by", second]))
    errors = (_error(client(["block", second, "--by", first])), _error(client(["block", first, "--by", first])))
    assert errors == ({"type": "CycleError", "message": f"blocking {second} on {first} would create a cycle"},
                      {"type": "CycleError", "message": f"blocking {first} on {first} would create a cycle"})
    assert _data(client(["show", second]))["blocked_by"] == []


def test_blockers_added_by_block_are_ascending_in_every_answer(client, home):
    card, *others = [_data(client(["add", "--title", title]))["id"] for title in ("X", "A", "B")]
    blocks = [_data(client(["block", card, "--by", other])) for other in sorted(others, reverse=True)]
    answers = [blocks[-1], _data(client(["show", card])), _data(client(["list"]))[0], _data(client(["update", card, "--title", "Y"]))]
    assert [(answer["blocked_by"], [entry["id"] for entry in answer["blockers"]]) for answer in answers] == [
        (sorted(others), sorted(others))] * 4


def test_blockers_may_be_of_another_project_and_a_foreign_card_is_refused(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    entry = {"id": far, "kind": "card", "project": {"id": away["id"], "name": "away"}, "title": "Far", "status": "todo",
             "released": False}
    assert _data(client(["block", mine, "--by", far]))["blockers"] == [entry]
    assert _data(client(["add", "--title", "t", "--blocked-by", far]))["blockers"] == [entry]
    foreign = {"type": "CardNotFoundError",
               "message": f"no card with id {far} in this project; it belongs to project away ({away['id']})"}
    assert (_error(client(["block", far, "--by", mine])), _error(client(["unblock", far, "--by", mine]))) == (foreign, foreign)
    assert _data(client(["show", far]))["blocked_by"] == []
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["update", far, "--status", "done"]))
    monkeypatch.chdir(tmp_path / "home")
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blockers"]) == ("todo", [{**entry, "status": "done", "released": True}])


def test_block_accepts_an_issue_and_refuses_a_document(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    monkeypatch.chdir(tmp_path / "home")
    issue = _issue_by_sql(settings, away["id"], "open")
    document = _document_by_sql(settings, away["id"])
    blocked = _data(client(["block", mine, "--by", issue]))
    entries = [(entry["kind"], entry["status"], entry["released"]) for entry in blocked["blockers"]]
    assert (blocked["status"], entries) == ("blocked", [("issue", "open", False)])
    _sql(settings, "UPDATE issues SET status = 'closed' WHERE id = ?", issue)
    assert _data(client(["show", mine]))["status"] == "todo"
    assert _error(client(["block", mine, "--by", document])) == {
        "type": "InvalidBlockerError", "message": "a document can't block a card; only cards and issues can"}


def test_unblock_removes_an_edge_to_an_id_never_stored(client, settings, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    _block_by_sql(settings, mine, NEVER)
    unblocked = _data(client(["unblock", mine, "--by", NEVER]))
    assert (unblocked["status"], unblocked["blocked_by"]) == ("todo", [])


def test_a_repeated_block_is_the_stores_refusal_and_keeps_one_edge(client, settings, home):
    blocker = _data(client(["add", "--title", "B"]))["id"]
    card = _data(client(["add", "--title", "A"]))["id"]
    _data(client(["block", card, "--by", blocker]))
    result = client(["block", card, "--by", blocker])
    assert (result.exit_code, isinstance(result.exception, sqlite3.IntegrityError), '"ok"' in result.stdout) == (1, True, False)
    assert _sql(settings, "SELECT card_id, blocks_on_id FROM blocked_by") == [(card, blocker)]


def test_add_with_a_blocker_given_twice_is_the_stores_refusal_and_stores_nothing(client, settings, home):
    blocker = _data(client(["add", "--title", "B"]))["id"]
    result = client(["add", "--title", "t", "--blocked-by", blocker, "--blocked-by", blocker])
    assert (result.exit_code, isinstance(result.exception, sqlite3.IntegrityError), '"ok"' in result.stdout) == (1, True, False)
    assert (_cards(settings), _sql(settings, "SELECT card_id, blocks_on_id FROM blocked_by")) == ([(blocker, "B")], [])


@pytest.mark.parametrize("args", [
    pytest.param(["block", "x", "--by", "y"], id="block (brd test_cli.py:395)"),
    pytest.param(["unblock", "x", "--by", "y"], id="unblock (brd test_cli.py:395)"),
])
def test_block_and_unblock_outside_every_project_are_refused(client, tmp_path: Path, monkeypatch, home, args):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(args)) == {"type": "ProjectNotFoundError", "message": message}


@pytest.mark.parametrize("args", [
    pytest.param(["block", "x"], id="block without --by"),
    pytest.param(["unblock"], id="unblock without arguments"),
])
def test_block_and_unblock_without_their_arguments_are_usage_errors(client, home, args):
    result = client(args)
    assert (result.exit_code, result.stdout) == (2, "")


NODE_KEYS = ["id", "title", "description", "status", "blocked_by", "blockers", "created_at", "updated_at", "children"]


def test_tree_of_a_new_project_is_an_empty_list(client, home):
    assert _data(client(["tree"])) == []


def test_tree_answers_a_root_card_as_a_node(client, home):
    card = _data(client(["add", "--title", "Root card"]))
    [node] = _data(client(["tree"]))
    assert (list(node), node["title"], node["status"], node["children"], str(UUID(node["id"], version=4))) == (
        NODE_KEYS, "Root card", "todo", [], card["id"])
    assert [node[key] for key in ("description", "blocked_by", "blockers", "created_at", "updated_at")] == [
        None, [], [], card["created_at"], card["updated_at"]]


def test_tree_rooted_at_a_parent_holds_its_child_and_rooted_at_the_child_holds_it_alone(client, home):
    parent = _data(client(["add", "--title", "Parent"]))["id"]
    child = _data(client(["add", "--title", "Child", "--parent", parent]))["id"]
    [rooted] = _data(client(["tree", parent]))
    assert (rooted["id"], [(item["id"], item["title"], item["children"]) for item in rooted["children"]]) == (
        parent, [(child, "Child", [])])
    assert [(item["id"], item["children"]) for item in _data(client(["tree", child]))] == [(child, [])]


def test_tree_lists_the_roots_in_creation_order_and_a_nested_card_under_its_parent(client, home):
    roots = [_data(client(["add", "--title", title]))["id"] for title in ("R1", "R2", "R3")]
    nested = _data(client(["add", "--title", "N", "--parent", roots[1]]))["id"]
    tree = _data(client(["tree"]))
    assert [(node["id"], [child["id"] for child in node["children"]]) for node in tree] == [
        (roots[0], []), (roots[1], [nested]), (roots[2], [])]


def test_tree_of_an_unknown_card_is_refused(client, home):
    assert _error(client(["tree", "nope"])) == {"type": "CardNotFoundError", "message": "no card with id nope"}


def test_tree_nodes_carry_their_blockers_a_not_found_one_included(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    blocker = _data(client(["add", "--title", "B"]))["id"]
    blocked = _data(client(["add", "--title", "A", "--parent", parent, "--blocked-by", blocker]))["id"]
    entry = {"id": blocker, "kind": "card", "project": {"id": home["id"], "name": "home"}, "title": "B", "status": "todo",
             "released": False}
    [child] = _data(client(["tree", parent]))[0]["children"]
    assert (child["id"], child["status"], child["blocked_by"], child["blockers"]) == (blocked, "blocked", [blocker], [entry])
    _block_by_sql(settings, blocked, NEVER)
    [child] = _data(client(["tree", parent]))[0]["children"]
    entries = sorted([entry, NOT_FOUND], key=lambda item: item["id"])
    assert (child["status"], child["blocked_by"], child["blockers"]) == ("blocked", sorted([blocker, NEVER]), entries)


def test_a_done_blocker_releases_the_subtask_in_the_tree(client, home):
    story = _data(client(["add", "--title", "Story"]))["id"]
    blocker = _data(client(["add", "--title", "Blocker"]))["id"]
    subtask = _data(client(["add", "--title", "Subtask", "--parent", story, "--blocked-by", blocker]))["id"]
    before = [(child["id"], child["status"]) for child in _data(client(["tree", story]))[0]["children"]]
    _data(client(["update", blocker, "--status", "done"]))
    after = [(child["id"], child["status"]) for child in _data(client(["tree", story]))[0]["children"]]
    assert (before, after) == ([(subtask, "blocked")], [(subtask, "todo")])


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:141)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:142)"),
])
def test_tree_never_leaks_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    mine = _data(client(["add", "--title", "Home card"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    result = client(["tree"])
    assert [node["id"] for node in _data(result)] == [mine]
    assert (far in result.stdout, "AWAY-MARKER" in result.stdout) == (False, False)


def test_tree_of_a_card_of_another_project_is_refused_with_its_owner(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    result = client(["tree", far])
    message = f"no card with id {far} in this project; it belongs to project away ({away['id']})"
    assert (_error(result), "AWAY-MARKER" in result.stdout) == ({"type": "CardNotFoundError", "message": message}, False)


def test_tree_shows_a_blocker_of_another_project_with_its_project(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _data(client(["block", mine, "--by", far]))
    [node] = _data(client(["tree"]))
    entry = {"id": far, "kind": "card", "project": {"id": away["id"], "name": "away"}, "title": "Far", "status": "todo",
             "released": False}
    assert (node["id"], node["status"], node["blockers"]) == (mine, "blocked", [entry])


def test_tree_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["tree"])) == {"type": "ProjectNotFoundError", "message": message}


def test_tree_with_two_card_ids_is_a_usage_error(client, home):
    result = client(["tree", "a", "b"])
    assert (result.exit_code, result.stdout) == (2, "")


def _shown(result) -> str:
    assert (result.exit_code, result.stderr) == (0, "")
    return result.stdout


def _refused(result) -> str:
    assert (result.exit_code, result.stderr) == (1, "")
    return result.stdout


def test_pretty_tree_of_a_new_project_is_one_empty_line(client, home):
    assert _shown(client(["tree", "--pretty"])) == "\n"


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_pretty_tree_draws_brds_text_and_not_json(client, home, flag):
    parent = _data(client(["add", "--title", "Parent"]))["id"]
    child = _data(client(["add", "--title", "Child", "--parent", parent]))["id"]
    assert _shown(client(["tree", flag])) == f"└── Parent [todo] ({parent})\n    └── Child [todo] ({child})\n"


def test_pretty_tree_of_an_unknown_card_is_the_error_line(client, home):
    assert _refused(client(["tree", "nope", "--pretty"])) == "Error (CardNotFoundError): no card with id nope\n"


def test_pretty_tree_shows_blocked_and_no_blocked_by_line(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    blocker = _data(client(["add", "--title", "B"]))["id"]
    blocked = _data(client(["add", "--title", "A", "--parent", parent, "--blocked-by", blocker]))["id"]
    _block_by_sql(settings, blocked, NEVER)
    drawn = f"├── P [todo] ({parent})\n│   └── A [blocked] ({blocked})\n└── B [todo] ({blocker})\n"
    assert _shown(client(["tree", "--pretty"])) == drawn


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:141)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:142)"),
])
def test_pretty_tree_never_leaks_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    mine = _data(client(["add", "--title", "Home card"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    assert _shown(client(["tree", "--pretty"])) == f"└── Home card [todo] ({mine})\n"
    assert far not in _shown(client(["tree", "--human"]))


def test_pretty_tree_of_a_card_of_another_project_is_the_error_line(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    message = f"no card with id {far} in this project; it belongs to project away ({away['id']})"
    assert _refused(client(["tree", far, "--pretty"])) == f"Error (CardNotFoundError): {message}\n"


def test_pretty_tree_outside_every_project_is_the_error_line(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _refused(client(["tree", "--pretty"])) == f"Error (ProjectNotFoundError): {message}\n"


def test_tree_of_a_card_blocked_by_a_forgotten_projects_card_reads_blocked(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["add", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _block_by_sql(settings, mine, theirs)
    _data(client(["forget", "--project", away["id"]]))
    [node] = _data(client(["tree", mine]))
    assert (node["status"], node["blocked_by"], node["blockers"]) == ("blocked", [theirs], [{**NOT_FOUND, "id": theirs}])
    assert _shown(client(["tree", mine, "--pretty"])) == f"└── Mine [blocked] ({mine})\n"


def _ids(result) -> list[str]:
    return [item["id"] for item in _data(result)]


def test_next_of_a_new_project_is_an_empty_list(client, home):
    assert _data(client(["next"])) == []


def test_next_answers_ready_cards_oldest_first_as_details_and_keeps_the_first_n(client, home):
    first = _data(client(["add", "--title", "First"]))
    second = _data(client(["add", "--title", "Second"]))
    ready = _data(client(["next"]))
    assert ([item["id"] for item in ready], [item["status"] for item in ready], [list(item) for item in ready]) == (
        [first["id"], second["id"]], ["todo", "todo"], [KEYS, KEYS])
    assert ready == [first, second]
    assert (_ids(client(["next", "--limit", "1"])), _data(client(["next", "--limit", "0"]))) == ([first["id"]], [])


def test_next_leaves_out_a_blocked_card_its_child_and_every_container(client, home):
    story = _data(client(["add", "--title", "Story"]))["id"]
    blocker = _data(client(["add", "--title", "Blocker"]))["id"]
    _data(client(["block", story, "--by", blocker]))
    _data(client(["add", "--title", "Subtask", "--parent", story]))
    assert _ids(client(["next"])) == [blocker]


def test_next_with_a_parent_answers_its_ready_direct_children(client, home):
    milestone = _data(client(["add", "--title", "Milestone"]))["id"]
    story_a = _data(client(["add", "--title", "Story A", "--parent", milestone]))["id"]
    story_b = _data(client(["add", "--title", "Story B", "--parent", milestone]))["id"]
    _data(client(["block", story_b, "--by", story_a]))
    assert _ids(client(["next", "--parent", milestone])) == [story_a]


def test_a_done_blocker_puts_its_subtask_in_next_and_never_the_story(client, home):
    story = _data(client(["add", "--title", "Story"]))["id"]
    blocker = _data(client(["add", "--title", "Blocker"]))["id"]
    subtask = _data(client(["add", "--title", "Subtask", "--parent", story, "--blocked-by", blocker]))["id"]
    before = _ids(client(["next"]))
    _data(client(["update", blocker, "--status", "done"]))
    assert (before, _ids(client(["next"]))) == ([blocker], [subtask])


def test_next_with_an_unknown_parent_is_refused(client, home):
    assert _error(client(["next", "--parent", "nope"])) == {"type": "CardNotFoundError", "message": "no card with id nope"}


def test_a_card_blocked_by_an_id_never_stored_is_not_ready(client, settings, home):
    held = _data(client(["add", "--title", "Held"]))["id"]
    free = _data(client(["add", "--title", "Free"]))["id"]
    _block_by_sql(settings, held, NEVER)
    assert _ids(client(["next"])) == [free]


def test_an_open_issue_holds_a_card_out_of_next_and_a_closed_one_releases_it(client, settings, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    issue = _issue_by_sql(settings, home["id"], "open")
    _block_by_sql(settings, mine, issue)
    before = _data(client(["next"]))
    _sql(settings, "UPDATE issues SET status = 'closed' WHERE id = ?", issue)
    assert (before, _ids(client(["next"]))) == ([], [mine])


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:139)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:140)"),
])
def test_next_never_leaks_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    story = _data(client(["add", "--title", "Home story"]))["id"]
    child = _data(client(["add", "--title", "Home child", "--parent", story]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    far_child = _data(client(["add", "--title", "AWAY-MARKER child", "--parent", far]))["id"]
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    results = [client(args) for args in (["next"], ["next", "--parent", story])]
    assert [_ids(result) for result in results] == [[child], [child]]
    assert [[far in result.stdout, far_child in result.stdout, "AWAY-MARKER" in result.stdout] for result in results] == [
        [False, False, False]] * 2


def test_next_with_a_parent_of_another_project_is_refused_with_its_owner(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    result = client(["next", "--parent", far])
    message = f"no card with id {far} in this project; it belongs to project away ({away['id']})"
    assert (_error(result), "AWAY-MARKER" in result.stdout) == ({"type": "CardNotFoundError", "message": message}, False)


def test_a_blocker_of_another_project_holds_a_card_out_of_next_until_it_is_done(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _data(client(["block", mine, "--by", far]))
    before = _data(client(["next"]))
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["update", far, "--status", "done"]))
    monkeypatch.chdir(tmp_path / "home")
    assert (before, _ids(client(["next"]))) == ([], [mine])


def test_a_card_blocked_by_a_forgotten_projects_card_is_not_ready_on_the_board_or_under_its_parent(client, settings, tmp_path: Path,
                                                                                                   monkeypatch, home):
    story = _data(client(["add", "--title", "Story"]))["id"]
    mine = _data(client(["add", "--title", "Mine", "--parent", story]))["id"]
    sibling = _data(client(["add", "--title", "Sibling", "--parent", story]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["add", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _block_by_sql(settings, mine, theirs)
    _data(client(["forget", "--project", away["id"]]))
    assert (_ids(client(["next"])), _ids(client(["next", "--parent", story]))) == ([sibling], [sibling])


def test_next_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["next"])) == {"type": "ProjectNotFoundError", "message": message}


def test_next_with_a_limit_that_is_no_integer_is_a_usage_error(client, home):
    result = client(["next", "--limit", "x"])
    assert (result.exit_code, result.stdout) == (2, "")


def _python(result) -> dict:
    stdout = _shown(result)
    assert stdout.count("\n") == 1
    with pytest.raises(json.JSONDecodeError):
        json.loads(stdout)
    return ast.literal_eval(stdout)


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_pretty_add_prints_the_detail_as_python_text_not_json(client, home, flag):
    card = _python(client(["add", "--title", "First", flag]))
    assert (list(card), {**card, "project": {"id": home["id"], "name": "home"}}) == (KEYS, _data(client(["show", card["id"]])))


def test_pretty_add_of_a_title_holding_both_quotes_reads_back_as_given(client, home):
    title = 'it\'s "quoted"'
    assert _python(client(["add", "--title", title, "--pretty"]))["title"] == title


def test_pretty_update_block_and_unblock_print_the_detail_as_python_text(client, home):
    card = _data(client(["add", "--title", "A"]))["id"]
    blocker = _data(client(["add", "--title", "B"]))["id"]
    project = {"id": home["id"], "name": "home"}
    updated = _python(client(["update", card, "--status", "done", "--human"]))
    assert {**updated, "project": project} == _data(client(["show", card]))
    blocked = _python(client(["block", card, "--by", blocker, "--pretty"]))
    assert ({**blocked, "project": project}, blocked["blocked_by"]) == (_data(client(["show", card])), [blocker])
    unblocked = _python(client(["unblock", card, "--by", blocker, "--pretty"]))
    assert ({**unblocked, "project": project}, unblocked["blocked_by"]) == (_data(client(["show", card])), [])


def test_pretty_delete_prints_the_deleted_ids_in_order(client, home):
    card = _data(client(["add", "--title", "A"]))["id"]
    parent = _data(client(["add", "--title", "P"]))["id"]
    child = _data(client(["add", "--title", "K", "--parent", parent]))["id"]
    assert _shown(client(["delete", card, "--pretty"])) == f"{{'deleted': ['{card}']}}\n"
    assert _shown(client(["delete", parent, "--cascade", "--human"])) == f"{{'deleted': ['{child}', '{parent}']}}\n"


def test_pretty_refusals_of_add_update_delete_and_block_are_one_error_line(client, home):
    card = _data(client(["add", "--title", "A"]))["id"]
    parent = _data(client(["add", "--title", "P"]))["id"]
    _data(client(["add", "--title", "K", "--parent", parent]))
    refusals = [_refused(client(args)) for args in (
        ["update", card, "--status", "blocked", "--human"],
        ["delete", parent, "--pretty"],
        ["block", card, "--by", card, "--pretty"],
        ["add", "--title", "T", "--parent", "nope", "--pretty"],
    )]
    assert refusals == [
        "Error (InvalidStatusError): status cannot be set to 'blocked' directly; it is derived\n",
        f"Error (CardHasChildrenError): card {parent} has children; use --cascade to delete them too\n",
        f"Error (CycleError): blocking {card} on {card} would create a cycle\n",
        "Error (CardNotFoundError): no card with id nope\n",
    ]


def test_pretty_add_outside_every_project_is_the_error_line(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _refused(client(["add", "--title", "T", "--pretty"])) == f"Error (ProjectNotFoundError): {message}\n"


def test_the_flag_changes_nothing_written(client, home):
    _python(client(["add", "--title", "T", "--pretty"]))
    assert [item["title"] for item in _data(client(["list"]))] == ["T"]


def test_pretty_list_is_one_line_per_card_and_never_a_blocked_by_line(client, settings, home):
    card = _data(client(["add", "--title", "C"]))["id"]
    assert _shown(client(["list", "--pretty"])) == f"{card}  [todo]  C\n"
    _block_by_sql(settings, card, NEVER)
    assert _shown(client(["list", "--human"])) == f"{card}  [blocked]  C\n"


def test_pretty_list_and_next_of_a_new_project_are_one_empty_line(client, home):
    assert (_shown(client(["list", "--pretty"])), _shown(client(["next", "--human"]))) == ("\n", "\n")


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_pretty_next_is_one_line_per_ready_card_and_not_json(client, home, flag):
    first = _data(client(["add", "--title", "First"]))["id"]
    stdout = _shown(client(["next", flag]))
    with pytest.raises(json.JSONDecodeError):
        json.loads(stdout)
    assert stdout == f"{first}  [todo]  First\n"


def _two_projects(client, tmp_path: Path, monkeypatch) -> dict:
    story = _data(client(["add", "--title", "Home story"]))["id"]
    task = _data(client(["add", "--title", "Home task", "--parent", story]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    far_child = _data(client(["add", "--title", "AWAY-MARKER child", "--parent", far]))["id"]
    return {"story": story, "task": task, "away": away["id"], "far": far, "far_child": far_child}


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:141)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:178)"),
])
def test_pretty_list_and_next_never_leak_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    ids = _two_projects(client, tmp_path, monkeypatch)
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    runs = (["list"], ["list", "--status", "todo"], ["list", "--parent", ids["story"]], ["next"], ["next", "--parent", ids["story"]])
    outputs = [_shown(client([*args, "--pretty"])) for args in runs]
    assert [["Home task" in out, ids["far"] in out, ids["far_child"] in out, "AWAY-MARKER" in out] for out in outputs] == [
        [True, False, False, False]] * 5


def test_pretty_list_and_next_under_a_parent_of_another_project(client, tmp_path: Path, monkeypatch, home):
    ids = _two_projects(client, tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path / "home")
    message = f"no card with id {ids['far']} in this project; it belongs to project away ({ids['away']})"
    listed = _shown(client(["list", "--parent", ids["far"], "--pretty"]))
    refused = _refused(client(["next", "--parent", ids["far"], "--pretty"]))
    assert (listed, refused) == ("\n", f"Error (CardNotFoundError): {message}\n")


def test_pretty_list_outside_every_project_is_the_error_line(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _refused(client(["list", "--human"])) == f"Error (ProjectNotFoundError): {message}\n"


def test_pretty_show_of_a_card_blocked_by_a_local_card(client, home):
    first = _data(client(["add", "--title", "A"]))["id"]
    second = _data(client(["add", "--title", "B", "--blocked-by", first]))["id"]
    assert _shown(client(["show", second, "--pretty"])) == f"B  [blocked]  ({second})\nblocked by: [[A]] (card)\n"


def test_pretty_show_prints_the_description_after_an_empty_line(client, home):
    card = _data(client(["add", "--title", "Parser", "--description", "line one\nline two"]))["id"]
    assert _shown(client(["show", card, "--human"])) == f"Parser  [todo]  ({card})\n\nline one\nline two\n"


@pytest.mark.parametrize("blocker, entry", [
    pytest.param(lambda settings, home: _issue_by_sql(settings, home["id"], "open"), lambda blocker: "[[An issue]] (issue, open)",
                 id="a local open issue (brd test_pretty.py:17)"),
    pytest.param(lambda settings, home: NEVER, lambda blocker: f"not-found {blocker}", id="an id never stored (brd test_cli.py:1164)"),
])
def test_pretty_show_names_each_kind_of_blocker(client, settings, home, blocker, entry):
    card = _data(client(["add", "--title", "Mine"]))["id"]
    blocker_id = blocker(settings, home)
    _block_by_sql(settings, card, blocker_id)
    assert _shown(client(["show", card, "--pretty"])) == f"Mine  [blocked]  ({card})\nblocked by: {entry(blocker_id)}\n"


def test_pretty_show_names_the_project_of_a_foreign_blocker(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    other = _data(client(["add", "--title", "Other"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _data(client(["block", mine, "--by", far]))
    _block_by_sql(settings, other, _issue_by_sql(settings, away["id"], "open"), _document_by_sql(settings, away["id"]))
    shown = (_shown(client(["show", mine, "--pretty"])), _shown(client(["show", other, "--pretty"])))
    assert shown == (f"Mine  [blocked]  ({mine})\nblocked by: away: Far\n",
                     f"Other  [blocked]  ({other})\nblocked by: away: An issue, away: Notes\n")


def test_pretty_show_of_another_projects_card_treats_that_project_as_local(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Y"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "X"]))["id"]
    held = _data(client(["add", "--title", "Held"]))["id"]
    _data(client(["block", held, "--by", far]))
    _data(client(["block", held, "--by", mine]))
    monkeypatch.chdir(tmp_path / "home")
    entries = {far: "[[X]] (card)", mine: "home: Y"}
    line = ", ".join(entries[blocker] for blocker in _data(client(["show", held]))["blocked_by"])
    assert _shown(client(["show", held, "--pretty"])) == f"Held  [blocked]  ({held})\nblocked by: {line}\n"


def test_pretty_show_of_a_blocker_whose_project_is_forgotten_reads_not_found(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["add", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _block_by_sql(settings, mine, theirs)
    _data(client(["forget", "--project", away["id"]]))
    assert _shown(client(["show", mine, "--pretty"])) == f"Mine  [blocked]  ({mine})\nblocked by: not-found {theirs}\n"


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:141)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:178)"),
])
def test_pretty_show_of_a_home_card_never_leaks_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    ids = _two_projects(client, tmp_path, monkeypatch)
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    assert _shown(client(["show", ids["task"], "--pretty"])) == f"Home task  [todo]  ({ids['task']})\n"


def test_pretty_show_of_an_unknown_id_is_the_error_line(client, home):
    assert _refused(client(["show", "nope", "--pretty"])) == "Error (CardNotFoundError): no card, issue, or document with id nope\n"


def test_pretty_show_without_an_id_is_a_usage_error(client, home):
    result = client(["show", "--pretty"])
    assert (result.exit_code, result.stdout) == (2, "")


def test_the_workflow_from_init_to_a_released_subtask(client, home):
    story = _data(client(["add", "--title", "Story: ship feature"]))["id"]
    blocker = _data(client(["add", "--title", "Subtask: write migration"]))["id"]
    subtask = _data(client(["add", "--title", "Subtask: write endpoint", "--parent", story, "--blocked-by", blocker]))["id"]
    before = [card["id"] for card in _data(client(["next"]))]
    _data(client(["update", blocker, "--status", "done"]))
    after = [card["id"] for card in _data(client(["next"]))]
    [root] = _data(client(["tree", story]))
    assert (before, after, root["id"], root["children"][0]["id"], _data(client(["projects"]))[0]["name"]) == (
        [blocker], [subtask], story, subtask, "home")


def test_pretty_show_lists_mixed_blockers_in_the_order_of_blocked_by(client, settings, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    foreign = _data(client(["add", "--title", "Foreign"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    lexer = _data(client(["add", "--title", "Lexer"]))["id"]
    mine = _data(client(["add", "--title", "mine", "--blocked-by", lexer, "--blocked-by", foreign]))["id"]
    _block_by_sql(settings, mine, NEVER)
    rendered = {lexer: "[[Lexer]] (card)", foreign: f"{away['name']}: Foreign", NEVER: f"not-found {NEVER}"}
    blocked_by = _data(client(["show", mine]))["blocked_by"]
    line = "blocked by: " + ", ".join(rendered[blocker] for blocker in blocked_by)
    assert (sorted(blocked_by), line in _shown(client(["show", mine, "--pretty"])).splitlines()) == (sorted(rendered), True)


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_pretty_show_tells_a_same_named_project_apart(client, tmp_path: Path, monkeypatch, home, flag):
    mine = _data(client(["add", "--title", "mine"]))["id"]
    twin_folder = tmp_path / "twin"
    twin_folder.mkdir()
    monkeypatch.chdir(twin_folder)
    twin = _data(client(["init", "--name", home["name"]]))
    twin_card = _data(client(["add", "--title", "Twin"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _data(client(["block", mine, "--by", twin_card]))
    lines = _shown(client(["show", mine, flag])).splitlines()
    assert (twin["name"], twin["id"] != home["id"], f"blocked by: {home['name']}: Twin" in lines,
            "blocked by: [[Twin]] (card)" in lines) == ("home", True, True, False)


def test_every_card_answer_carries_foreign_blockers_in_the_order_of_blocked_by(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    foreign = _data(client(["add", "--title", "Foreign"]))["id"]
    foreign_issue = _data(client(["issue", "open", "--title", "Foreign issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    owner = {"id": away["id"], "name": away["name"]}
    expected = {
        foreign: {"id": foreign, "kind": "card", "project": owner, "title": "Foreign", "status": "todo", "released": False},
        foreign_issue: {"id": foreign_issue, "kind": "issue", "project": owner, "title": "Foreign issue", "status": "open",
                        "released": False},
    }
    mine = _data(client(["add", "--title", "mine"]))["id"]
    _data(client(["block", mine, "--by", foreign]))
    blocked = _data(client(["block", mine, "--by", foreign_issue]))
    [listed] = [card for card in _data(client(["list"])) if card["id"] == mine]
    [node] = [node for node in _data(client(["tree"])) if node["id"] == mine]
    answers = [blocked, _data(client(["show", mine])), listed, node]
    assert [(sorted(answer["blocked_by"]), answer["blockers"] == [expected[b] for b in answer["blocked_by"]]) for answer in answers] == [
        (sorted([foreign, foreign_issue]), True)] * 4
    added = _data(client(["add", "--title", "t", "--blocked-by", foreign]))
    updated = _data(client(["update", added["id"], "--title", "t2"]))
    unblocked = _data(client(["unblock", mine, "--by", foreign]))
    free = _data(client(["add", "--title", "free"]))["id"]
    assert ((added["blocked_by"], added["blockers"]), updated["blockers"], (unblocked["blocked_by"], unblocked["blockers"]),
            [card["blockers"] for card in _data(client(["next"])) if card["id"] == free]) == (
        ([foreign], [expected[foreign]]), [expected[foreign]], ([foreign_issue], [expected[foreign_issue]]), [[]])


def test_a_card_blocked_by_a_forgotten_projects_card_stays_blocked_until_unblocked(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["add", "--title", "theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "mine"]))["id"]
    _data(client(["block", mine, "--by", theirs]))
    _data(client(["ref", "add", mine, theirs]))
    _data(client(["forget", "--project", away["id"]]))
    gone = [{"id": theirs, "kind": None, "project": None, "title": None, "status": "not-found", "released": False}]
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blocked_by"], shown["blockers"], shown["refs"]) == (
        "blocked", [theirs], gone, [{"id": theirs, "kind": None, "title": None, "origin": "explicit"}])
    ready = [card["id"] for card in _data(client(["next"]))]
    listed = [(card["id"], card["status"], card["blockers"]) for card in _data(client(["list"]))]
    nodes = [(node["id"], node["status"], node["blockers"]) for node in _data(client(["tree"]))]
    assert (ready, listed, nodes) == ([], [(mine, "blocked", gone)], [(mine, "blocked", gone)])
    texts = (_shown(client(["show", mine, "--pretty"])), _shown(client(["list", "--pretty"])), _shown(client(["tree", "--pretty"])))
    assert (f"blocked by: not-found {theirs}" in texts[0].splitlines(), "blocked by" in texts[1] + texts[2]) == (True, False)
    unblocked = _data(client(["unblock", mine, "--by", theirs]))
    assert ((unblocked["blocked_by"], unblocked["status"]), mine in [card["id"] for card in _data(client(["next"]))],
            _data(client(["ref", "remove", mine, theirs]))["refs"]) == (([], "todo"), True, [])
    assert (_error(client(["block", mine, "--by", theirs]))["type"], _error(client(["ref", "add", mine, theirs]))["type"]) == (
        "CardNotFoundError", "EntityNotFoundError")


def test_list_from_an_unregistered_folder_is_refused_and_registers_nothing(client, settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "repo"
    folder.mkdir()
    monkeypatch.chdir(folder)
    error = _error(client(["list"]))
    assert (error, _sql(settings, "SELECT COUNT(*) FROM projects")) == (
        {"type": "ProjectNotFoundError", "message": f"no registered project at or above {folder.resolve()}; run `unlit init` there"},
        [(0,)])


def test_show_of_a_parent_and_of_its_blocked_child(client, home):
    parent = _data(client(["add", "--title", "Parent"]))["id"]
    blocker = _data(client(["add", "--title", "Blocker"]))["id"]
    child = _data(client(["add", "--title", "Child", "--parent", parent, "--blocked-by", blocker]))["id"]
    up, down = _data(client(["show", parent])), _data(client(["show", child]))
    assert ((up["children"], up["blocked_by"]), (down["parent_id"], down["children"], down["blocked_by"], down["status"])) == (
        ([child], []), (parent, [], [blocker], "blocked"))


def test_foreign_blockers_hold_a_card_until_both_are_unblocked(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    foreign = _data(client(["add", "--title", "Foreign"]))["id"]
    foreign_issue = _data(client(["issue", "open", "--title", "Foreign issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "mine"]))["id"]
    _data(client(["block", mine, "--by", foreign]))
    blocked = _data(client(["block", mine, "--by", foreign_issue]))
    added = _data(client(["add", "--title", "t", "--blocked-by", foreign]))
    ready = [card["id"] for card in _data(client(["next"]))]
    _data(client(["unblock", mine, "--by", foreign]))
    unblocked = _data(client(["unblock", mine, "--by", foreign_issue]))
    assert ((sorted(blocked["blocked_by"]), blocked["status"]), (added["blocked_by"], added["status"]), mine in ready, added["id"] in ready,
            (unblocked["blocked_by"], unblocked["status"]), mine in [card["id"] for card in _data(client(["next"]))]) == (
        (sorted([foreign, foreign_issue]), "blocked"), ([foreign], "blocked"), False, False, ([], "todo"), True)


def test_list_from_a_deep_subfolder_answers_exactly_the_enclosing_projects_cards(client, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "Root card"]))["id"]
    deeper = tmp_path / "home" / "sub" / "deeper"
    deeper.mkdir(parents=True)
    monkeypatch.chdir(deeper)
    assert [item["id"] for item in _data(client(["list"]))] == [card]


def test_the_deepest_registered_root_wins_for_add_and_list(client, tmp_path: Path, monkeypatch, home):
    root = tmp_path / "home"
    sub = root / "sub"
    (sub / "x").mkdir(parents=True)
    root_card = _data(client(["add", "--title", "Root card"]))["id"]
    monkeypatch.chdir(sub)
    _data(client(["init"]))
    monkeypatch.chdir(sub / "x")
    sub_card = _data(client(["add", "--title", "Sub card"]))["id"]
    monkeypatch.chdir(sub)
    from_sub = [item["id"] for item in _data(client(["list"]))]
    monkeypatch.chdir(root)
    assert (from_sub, [item["id"] for item in _data(client(["list"]))]) == ([sub_card], [root_card])


SCOPED_TABLES = ("entities", "cards", "issues", "blocked_by")


@pytest.mark.parametrize("args, target", [
    pytest.param(lambda far: ["update", far["card"], "--status", "done"], "card",
                 id="update --status (brd test_project_scope.py:224)"),
    pytest.param(lambda far: ["update", far["child"], "--clear-parent"], "child",
                 id="update --clear-parent (brd test_project_scope.py:228)"),
    pytest.param(lambda far: ["block", far["card"], "--by", far["issue"]], "card",
                 id="block by its own project's issue (brd test_project_scope.py:255)"),
])
def test_a_command_on_another_projects_card_names_the_owner_and_writes_nothing(client, settings, tmp_path: Path, monkeypatch, home,
                                                                               args, target):
    away = _project(client, tmp_path / "away", monkeypatch)
    card = _data(client(["add", "--title", "Far"]))["id"]
    far = {"card": card, "child": _data(client(["add", "--title", "Far child", "--parent", card]))["id"],
           "issue": _data(client(["issue", "open", "--title", "Far issue"]))["id"]}
    monkeypatch.chdir(tmp_path / "home")
    before = [_sql(settings, f"SELECT * FROM {table} ORDER BY 1") for table in SCOPED_TABLES]
    error = _error(client(args(far)))
    message = f"no card with id {far[target]} in this project; it belongs to project away ({away['id']})"
    assert (error, [_sql(settings, f"SELECT * FROM {table} ORDER BY 1") for table in SCOPED_TABLES]) == (
        {"type": "CardNotFoundError", "message": message}, before)


def test_update_of_another_projects_issue_is_no_card_without_an_owner(client, settings, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    before = _sql(settings, "SELECT * FROM issues")
    assert (_error(client(["update", issue, "--title", "x"])), _sql(settings, "SELECT * FROM issues")) == (
        {"type": "CardNotFoundError", "message": f"no card with id {issue}"}, before)


def test_a_document_of_this_project_cannot_block_either(client, settings, tmp_path: Path, home):
    (tmp_path / "home" / "docs").mkdir()
    (tmp_path / "home" / "docs" / "notes.md").write_text("x", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    assert (_error(client(["block", mine, "--by", doc])), _sql(settings, "SELECT * FROM blocked_by")) == (
        {"type": "InvalidBlockerError", "message": "a document can't block a card; only cards and issues can"}, [])


def test_add_blocked_by_another_projects_document_is_refused_and_stores_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    (tmp_path / "away" / "docs").mkdir()
    (tmp_path / "away" / "docs" / "notes.md").write_text("x", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    assert (_error(client(["add", "--title", "n", "--blocked-by", doc])), _cards(settings), _sql(settings, "SELECT * FROM blocked_by")) == (
        {"type": "InvalidBlockerError", "message": "a document can't block a card; only cards and issues can"}, [], [])


def test_a_refused_self_block_keeps_the_cards_blockers(client, home):
    first = _data(client(["add", "--title", "A"]))["id"]
    second = _data(client(["add", "--title", "B"]))["id"]
    _data(client(["block", first, "--by", second]))
    assert (_error(client(["block", first, "--by", first])), _data(client(["show", first]))["blocked_by"]) == (
        {"type": "CycleError", "message": f"blocking {first} on {first} would create a cycle"}, [second])


def test_a_repeated_block_by_another_projects_card_is_the_stores_refusal_and_keeps_one_edge(client, settings, tmp_path: Path,
                                                                                             monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    _data(client(["block", mine, "--by", far]))
    result = client(["block", mine, "--by", far])
    assert (result.exit_code, isinstance(result.exception, sqlite3.IntegrityError), '"ok"' in result.stdout) == (1, True, False)
    assert _sql(settings, "SELECT card_id, blocks_on_id FROM blocked_by") == [(mine, far)]
