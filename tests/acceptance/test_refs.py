import ast
import json
import sqlite3
from pathlib import Path

import pytest

from unlit.bootstrap.settings import Settings

NO_ENTITY = {"type": "EntityNotFoundError", "message": "no entity with id nope"}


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


def _sql(settings: Settings, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(settings.data_dir / "unlit.db")
    try:
        rows = connection.execute(sql, parameters).fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


def _card(client, title: str) -> str:
    return _data(client(["add", "--title", title]))["id"]


def _entry(entity_id: str, kind: str | None, title: str | None, origin: str = "explicit") -> dict:
    return {"id": entity_id, "kind": kind, "title": title, "origin": origin}


def _doc(client, folder: Path, name: str, text: str, title: str) -> str:
    (folder / "docs").mkdir(exist_ok=True)
    (folder / "docs" / name).write_text(text, encoding="utf-8")
    return _data(client(["doc", "add", f"docs/{name}", "--title", title]))["id"]


@pytest.fixture
def home(client, tmp_path: Path, monkeypatch) -> dict:
    return _project(client, tmp_path / "home", monkeypatch)


@pytest.fixture
def away(client, tmp_path: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    card = _card(client, "Far")
    issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    return {"project": project, "card": card, "issue": issue}


def test_ref_add_shows_on_both_ends_and_ref_remove_takes_it_back(client, home):
    a, b = _card(client, "A"), _card(client, "B")
    added = _data(client(["ref", "add", a, b]))
    outgoing, incoming = _data(client(["show", a]))["refs"], _data(client(["show", b]))["referenced_by"]
    removed = _data(client(["ref", "remove", a, b]))
    after = (_data(client(["show", a]))["refs"], _data(client(["show", b]))["referenced_by"])
    assert (added, outgoing, incoming, removed, after) == (
        {"id": a, "refs": [_entry(b, "card", "B")]}, [_entry(b, "card", "B")], [_entry(a, "card", "A")], {"id": a, "refs": []}, ([], []))


def test_a_self_reference_is_refused_and_nothing_is_stored(client, home):
    a = _card(client, "A")
    assert (_error(client(["ref", "add", a, a])), _data(client(["show", a]))["refs"]) == (
        {"type": "SelfReferenceError", "message": f"{a} can't reference itself"}, [])


def test_a_repeated_add_or_remove_is_no_error(client, home):
    a, b = _card(client, "A"), _card(client, "B")
    adds = [_data(client(["ref", "add", a, b])) for _ in range(2)]
    removes = [_data(client(["ref", "remove", a, b])) for _ in range(2)]
    assert (adds, removes) == ([{"id": a, "refs": [_entry(b, "card", "B")]}] * 2, [{"id": a, "refs": []}] * 2)


def test_a_document_references_cards_ordered_by_id(client, tmp_path: Path, home):
    (tmp_path / "home" / "docs").mkdir()
    (tmp_path / "home" / "docs" / "notes.md").write_text("# Notes\n", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    a, b = _card(client, "A"), _card(client, "B")
    _data(client(["ref", "add", doc, b]))
    answer = _data(client(["ref", "add", doc, a]))
    expected = sorted([_entry(a, "card", "A"), _entry(b, "card", "B")], key=lambda entry: entry["id"])
    assert (answer["refs"], _data(client(["show", doc]))["refs"], _data(client(["show", a]))["referenced_by"]) == (
        expected, expected, [_entry(doc, "document", "notes")])


def test_another_projects_source_is_refused_its_targets_accepted(client, home, away):
    mine, far, far_issue = _card(client, "Mine"), away["card"], away["issue"]
    foreign = {"type": "CardNotFoundError",
               "message": f"no card with id {far} in this project; it belongs to project away ({away['project']['id']})"}
    refused = [_error(client(["ref", *args])) for args in (["add", far, mine], ["remove", far, mine], ["add", far, far],
                                                          ["add", far, "nope"])]
    untouched = (_data(client(["show", mine]))["refs"], _data(client(["show", far]))["refs"])
    added = _data(client(["ref", "add", mine, far_issue]))
    incoming = [entry["id"] for entry in _data(client(["show", far_issue]))["referenced_by"]]
    outgoing = [entry["id"] for entry in _data(client(["show", mine]))["refs"]]
    assert (refused, untouched, added, incoming, outgoing) == (
        [foreign] * 4, ([], []), {"id": mine, "refs": [_entry(far_issue, "issue", "Far issue")]}, [mine], [far_issue])


def test_an_unknown_source_is_no_entity_before_any_other_check(client, home):
    a = _card(client, "A")
    refused = [_error(client(["ref", *args])) for args in (["add", "nope", a], ["add", "nope", "nope"], ["remove", "nope", a])]
    assert (refused, _error(client(["ref", "add", a, "nope"]))) == ([NO_ENTITY] * 3, NO_ENTITY)


def test_ref_remove_checks_no_target(client, home):
    a = _card(client, "A")
    assert [_data(client(["ref", "remove", a, target])) for target in ("nope", a)] == [{"id": a, "refs": []}] * 2


def test_a_forgotten_target_reads_null_until_removed(client, home, away):
    mine, theirs = _card(client, "Mine"), away["card"]
    _data(client(["ref", "add", mine, theirs]))
    _data(client(["forget", "--project", away["project"]["id"]]))
    shown, text = _data(client(["show", mine]))["refs"], _shown(client(["show", mine, "--human"]))
    removed, again = _data(client(["ref", "remove", mine, theirs])), _error(client(["ref", "add", mine, theirs]))
    assert (shown, text, removed, again) == (
        [_entry(theirs, None, None)], f"Mine  [todo]  ({mine})\n\nrefs: not-found {theirs}\n", {"id": mine, "refs": []},
        {"type": "EntityNotFoundError", "message": f"no entity with id {theirs}"})


def test_deleting_either_end_removes_the_reference(client, home):
    a, b, c = _card(client, "A"), _card(client, "B"), _card(client, "C")
    _data(client(["ref", "add", a, b]))
    _data(client(["ref", "add", c, a]))
    _data(client(["delete", b]))
    _data(client(["delete", c]))
    shown = _data(client(["show", a]))
    assert (shown["refs"], shown["referenced_by"]) == ([], [])


def test_a_link_row_is_kept_by_ref_remove_and_shown_once_in_text(client, settings, home):
    a, b = _card(client, "A"), _card(client, "B")
    _data(client(["ref", "add", a, b]))
    _sql(settings, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'link')", a, b)
    both, text = _data(client(["show", a]))["refs"], _shown(client(["show", a, "--human"]))
    removed = _data(client(["ref", "remove", a, b]))
    assert (both, text, removed) == (
        [_entry(b, "card", "B"), _entry(b, "card", "B", "link")], f"A  [todo]  ({a})\n\nrefs: B (card)\n",
        {"id": a, "refs": [_entry(b, "card", "B", "link")]})


def test_pretty_ref_add_its_refusal_and_the_show_texts(client, home):
    a, b = _card(client, "A"), _card(client, "B")
    added = ast.literal_eval(_shown(client(["ref", "add", a, b, "--pretty"])))
    refused = _refused(client(["ref", "add", a, a, "--human"]))
    texts = (_shown(client(["show", a, "--human"])), _shown(client(["show", b, "--human"])))
    assert (added, refused, texts) == (
        {"id": a, "refs": [_entry(b, "card", "B")]}, f"Error (SelfReferenceError): {a} can't reference itself\n",
        (f"A  [todo]  ({a})\n\nrefs: B (card)\n", f"B  [todo]  ({b})\n\nreferenced by: A (card)\n"))


@pytest.mark.parametrize("args", [
    pytest.param(["ref", "add"], id="add without ids"),
    pytest.param(["ref", "add", "A"], id="add without a target"),
    pytest.param(["ref", "remove", "A"], id="remove without a target"),
])
def test_a_missing_id_is_a_usage_error(client, home, args):
    result = client(args)
    assert (result.exit_code, result.stdout) == (2, "")


def test_ref_alone_shows_the_group_help(client, home):
    assert "Explicit references between entities." in client(["ref"]).output


@pytest.mark.parametrize("verb", ["add", "remove"])
def test_a_ref_command_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, verb):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(["ref", verb, "x", "y"])) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {outside.resolve()}; run `unlit init` there"}


def test_a_description_link_is_a_link_reference_brd_test_cli_social_py_62(client, home):
    b = _card(client, "B")
    a = _data(client(["add", "--title", "A", "--description", f"depends on [[{b}]]"]))["id"]
    assert _data(client(["show", a]))["refs"] == [_entry(b, "card", "B", "link")]


def test_an_issue_body_and_a_comment_link_their_targets(client, home):
    a, b = _card(client, "A"), _card(client, "B")
    issue = _data(client(["issue", "open", "--title", "Q", "--body", f"about [[{a}]]"]))["id"]
    _data(client(["comment", "add", a, f"see [[{b}]]", "--author", "me"]))
    assert (_data(client(["show", issue]))["refs"], _data(client(["show", b]))["referenced_by"]) == (
        [_entry(a, "card", "A", "link")], [_entry(a, "card", "A", "link")])


def test_a_document_edited_on_disk_links_without_doc_update_brd_test_cli_docs_py_72(client, tmp_path: Path, home):
    root = tmp_path / "home"
    a = _card(client, "A")
    first = _doc(client, root, "first.md", "# First\n", "First")
    second = _doc(client, root, "second.md", "# Second\n", "Second")
    (root / "docs" / "first.md").write_text(f"see [[{a}]]\n", encoding="utf-8")
    (root / "docs" / "second.md").write_text("after [[first]]\n", encoding="utf-8")
    incoming = _data(client(["show", first]))["referenced_by"]
    linking = [entry["id"] for entry in _data(client(["show", a]))["referenced_by"]]
    assert (incoming, linking) == ([_entry(second, "document", "Second", "link")], [first])


def test_a_stem_resolves_in_the_project_owning_the_text_brd_test_project_scope_py_808(client, tmp_path: Path, monkeypatch, home):
    mine = _doc(client, tmp_path / "home", "notes.md", "# Home\n", "Home notes")
    _project(client, tmp_path / "away", monkeypatch)
    theirs = _doc(client, tmp_path / "away", "notes.md", "# Away\n", "Away notes")
    far = _data(client(["add", "--title", "Far", "--description", "see [[notes]] and [[later]]"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _doc(client, tmp_path / "home", "later.md", "# Later\n", "Later")
    task = _data(client(["add", "--title", "Task", "--description", "read [[notes]]"]))["id"]
    assert (_data(client(["show", far]))["refs"], _data(client(["show", task]))["refs"]) == (
        [_entry(theirs, "document", "Away notes", "link")], [_entry(mine, "document", "Home notes", "link")])


def test_pretty_show_renders_links_by_title_brd_test_pretty_py_4(client, home):
    spike = _card(client, "Tokenizer spike")
    parser = _data(client(["add", "--title", "Parser", "--description", f"after [[{spike}]] and [[ghost]]"]))["id"]
    made = _data(client(["comment", "add", parser, f"see [[{spike}|the spike]]", "--author", "me"]))["created_at"]
    shown, raw = _shown(client(["show", parser, "--human"])), _data(client(["show", parser]))
    assert (shown, raw["description"], raw["comments"][0]["body"]) == (
        f"Parser  [todo]  ({parser})\n\nafter [[Tokenizer spike]] and [[ghost]] (unresolved)\n\nrefs: Tokenizer spike (card)"
        f"\n\n── comments ──\nme · {made[:16].replace('T', ' ')}\n  see [[the spike]]\n",
        f"after [[{spike}]] and [[ghost]]", f"see [[{spike}|the spike]]")


def test_pretty_show_of_an_issue_and_its_document_brd_test_pretty_py_23(client, tmp_path: Path, home):
    notes = _doc(client, tmp_path / "home", "notes.md", "# Notes\n", "Design")
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "read [[notes]]"]))["id"]
    issue_text, doc_text = _shown(client(["show", issue, "--human"])), _shown(client(["show", notes, "--human"]))
    assert ("read [[Design]]" in issue_text, "referenced by: Q (issue)" in doc_text) == (True, True)


def test_pretty_show_renders_a_stem_by_the_owning_projects_document_brd_test_project_scope_py_850(client, tmp_path: Path,
                                                                                                  monkeypatch, home):
    _doc(client, tmp_path / "home", "notes.md", "# Home\n", "Home notes")
    _project(client, tmp_path / "away", monkeypatch)
    _doc(client, tmp_path / "away", "notes.md", "# Away\n", "Away notes")
    far = _data(client(["add", "--title", "Far", "--description", "see [[notes]]"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    assert _shown(client(["show", far, "--human"])) == f"Far  [todo]  ({far})\n\nsee [[Away notes]]\n\nrefs: Away notes (document)\n"
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["comment", "add", far, "also [[notes]]", "--author", "me"]))
    monkeypatch.chdir(tmp_path / "home")
    lines = _shown(client(["show", far, "--human"])).splitlines()
    assert ("  also [[Away notes]]" in lines, "Home notes" in "\n".join(lines)) == (True, False)


def test_pretty_comment_list_renders_links(client, home):
    b = _card(client, "B")
    a = _card(client, "A")
    _data(client(["comment", "add", a, f"see [[{b}]] and [[nowhere]]", "--author", "me"]))
    assert _shown(client(["comment", "list", a, "--human"])).splitlines()[1:] == ["  see [[B]] and [[nowhere]] (unresolved)"]


def test_a_comment_naming_a_stem_only_another_project_has_stays_unresolved(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    _doc(client, tmp_path / "away", "qnotes.md", "q", "Q notes")
    monkeypatch.chdir(tmp_path / "home")
    mine = _card(client, "Mine")
    _data(client(["comment", "add", mine, "see [[qnotes]]", "--author", "me"]))
    lines = _shown(client(["comment", "list", mine, "--pretty"])).splitlines()
    assert (_data(client(["show", mine]))["refs"], lines[1:]) == ([], ["  see [[qnotes]] (unresolved)"])


def test_renaming_a_document_links_this_projects_texts_and_not_another_projects(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far", "--description", "[[renamed]]"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "Mine", "--description", "[[renamed]]"]))["id"]
    doc = _doc(client, tmp_path / "home", "old.md", "x", "Old")
    (tmp_path / "home" / "docs" / "old.md").rename(tmp_path / "home" / "docs" / "renamed.md")
    _data(client(["doc", "update", doc, "--path", "docs/renamed.md"]))
    assert ([entry["id"] for entry in _data(client(["show", mine]))["refs"]], _data(client(["show", far]))["refs"]) == ([doc], [])


def test_pretty_show_renders_a_stem_in_an_own_text_by_this_projects_document(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    _doc(client, tmp_path / "away", "notes.md", "# Away\n", "Away notes")
    monkeypatch.chdir(tmp_path / "home")
    _doc(client, tmp_path / "home", "notes.md", "# Home\n", "Home notes")
    mine = _data(client(["add", "--title", "Mine", "--description", "see [[notes]]"]))["id"]
    lines = _shown(client(["show", mine, "--pretty"])).splitlines()
    assert ("see [[Home notes]]" in lines, "Away notes" in "\n".join(lines)) == (True, False)
