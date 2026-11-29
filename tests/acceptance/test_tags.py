import json
from pathlib import Path

import pytest

INVALID = {"type": "InvalidTagError", "message": "invalid tag 'bad tag': use lowercase letters, digits, '-', '_' and '/'"}


def _data(result) -> object:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (0, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"]) == (["ok", "data"], True)
    return document["data"]


def _error(result) -> dict:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (1, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"], list(document["error"])) == (["ok", "error"], False, ["type", "message"])
    return document["error"]


def _shown(result) -> str:
    assert (result.exit_code, result.stderr) == (0, "")
    return result.stdout


def _refused(result) -> str:
    assert (result.exit_code, result.stderr) == (1, "")
    return result.stdout


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "home"


@pytest.fixture
def home(client, root: Path, monkeypatch) -> dict:
    return _project(client, root, monkeypatch)


@pytest.fixture
def doc(client, root: Path, home) -> str:
    _write(root / "docs" / "a.md", "hello")
    return _data(client(["doc", "add", "docs/a.md"]))["id"]


@pytest.fixture
def away(client, tmp_path: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    _write(tmp_path / "away" / "docs" / "notes.md", "far")
    far = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    _data(client(["tag", "add", far, "t"]))
    monkeypatch.chdir(tmp_path / "home")
    return {"project": project, "doc": far}


def test_tag_add_remove_and_list_a_documents_tags(client, doc):
    added = _data(client(["tag", "add", doc, "one", "two"]))
    removed = _data(client(["tag", "remove", doc, "one"]))
    assert (added, removed, _data(client(["tag", "list"])), _data(client(["tag", "list", doc]))) == (
        {"id": doc, "tags": ["one", "two"]}, {"id": doc, "tags": ["two"]}, [{"tag": "two", "count": 1}],
        {"id": doc, "tags": ["two"]})


def test_tags_are_normalised_sorted_and_stored_once(client, doc):
    assert _data(client(["tag", "add", doc, "B", "#a", "A", " b "])) == {"id": doc, "tags": ["a", "b"]}


@pytest.mark.parametrize("verb", ["add", "remove"])
@pytest.mark.parametrize("make, message", [
    pytest.param(["add", "--title", "Work"], "cards can't be tagged", id="a card (brd test_cli_social.py:44)"),
    pytest.param(["issue", "open", "--title", "Q"], "issues can't be tagged", id="an issue"),
])
def test_a_card_or_an_issue_is_not_taggable(client, home, verb, make, message):
    entity = _data(client(make))["id"]
    refused = [_error(client(["tag", verb, entity, *tags])) for tags in (["x"], ["bad tag"])]
    assert refused == [{"type": "NotTaggableError", "message": message}] * 2


def test_an_own_cards_tag_list_is_empty(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    assert _data(client(["tag", "list", card])) == {"id": card, "tags": []}


@pytest.mark.parametrize("args", [
    pytest.param(["tag", "add", "nope", "x"], id="add (brd test_cli_social.py:45)"),
    pytest.param(["tag", "remove", "nope", "x"], id="remove"),
    pytest.param(["tag", "list", "nope"], id="list"),
])
def test_an_unknown_id_is_no_entity(client, home, args):
    assert _error(client(args)) == {"type": "EntityNotFoundError", "message": "no entity with id nope"}


def test_tag_list_of_a_project_without_tags_is_empty(client, home):
    assert (_data(client(["tag", "list"])), _shown(client(["tag", "list", "--pretty"]))) == ([], "\n")


def test_an_invalid_tag_is_refused_and_nothing_is_written(client, doc):
    refused_add = _error(client(["tag", "add", doc, "good", "bad tag"]))
    after_add = _data(client(["tag", "list", doc]))
    _data(client(["tag", "add", doc, "a"]))
    refused_remove = _error(client(["tag", "remove", doc, "a", "bad tag"]))
    assert (refused_add, after_add, refused_remove, _data(client(["tag", "list", doc]))) == (
        INVALID, {"id": doc, "tags": []}, INVALID, {"id": doc, "tags": ["a"]})


@pytest.mark.parametrize("args", [
    pytest.param(["tag", "add", "x", "t"], id="add"),
    pytest.param(["tag", "remove", "x", "t"], id="remove"),
    pytest.param(["tag", "list"], id="list"),
    pytest.param(["tag", "list", "x"], id="list one"),
])
def test_a_tag_command_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, args):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(args)) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {outside.resolve()}; run `unlit init` there"}


def test_another_projects_document_is_refused_and_its_tags_kept(client, tmp_path: Path, monkeypatch, home, away):
    far, owner = away["doc"], away["project"]
    foreign = {"type": "DocumentNotFoundError",
               "message": f"no document with id {far} in this project; it belongs to project away ({owner['id']})"}
    refused = [_error(client(["tag", *args])) for args in (["add", far, "x"], ["add", far, "bad tag"], ["remove", far, "t"],
                                                          ["list", far])]
    pretty = _refused(client(["tag", "list", far, "--pretty"]))
    here = _data(client(["tag", "list"]))
    monkeypatch.chdir(tmp_path / "away")
    assert (refused, pretty, here, _data(client(["tag", "list", far]))) == (
        [foreign] * 4, f"Error (DocumentNotFoundError): {foreign['message']}\n", [], {"id": far, "tags": ["t"]})


def test_deleting_a_document_deletes_its_tags(client, doc):
    _data(client(["tag", "add", doc, "x"]))
    assert (_data(client(["delete", doc])), _data(client(["tag", "list"]))) == ({"deleted": [doc]}, [])


def test_pretty_tag_text_is_brds(client, doc):
    added = _shown(client(["tag", "add", doc, "x", "--pretty"]))
    listed = _shown(client(["tag", "list", "--human"]))
    card = _data(client(["add", "--title", "Work"]))["id"]
    refused = _refused(client(["tag", "add", card, "x", "--pretty"]))
    assert (added, listed, refused) == (
        f"{{'id': '{doc}', 'tags': ['x']}}\n", "[{'tag': 'x', 'count': 1}]\n", "Error (NotTaggableError): cards can't be tagged\n")


@pytest.mark.parametrize("args", [
    pytest.param(["tag", "add"], id="add without an id"),
    pytest.param(["tag", "add", "x"], id="add without a tag"),
    pytest.param(["tag", "remove", "x"], id="remove without a tag"),
])
def test_a_tag_command_without_its_arguments_is_a_usage_error(client, home, args):
    assert client(args).exit_code == 2


def test_bare_tag_shows_the_group_help(client):
    shown = client(["tag"]).output
    assert ("Tag documents." in shown, "Add tags." in shown, "Remove tags." in shown) == (True, True, True)


def test_refused_tag_adds_leave_the_tag_list_empty(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    refused = [_error(client(["tag", "add", target, "x"]))["type"] for target in (card, "nope")]
    assert (refused, _data(client(["tag", "list"]))) == (["NotTaggableError", "EntityNotFoundError"], [])


def test_tag_add_on_another_projects_card_is_refused_and_writes_nothing(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    refused = _error(client(["tag", "add", far, "x"]))
    monkeypatch.chdir(tmp_path / "away")
    message = f"no card with id {far} in this project; it belongs to project away ({away['id']})"
    assert (refused, _data(client(["tag", "list"]))) == ({"type": "CardNotFoundError", "message": message}, [])
