import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
EXPORT = "brd_export_all.json"
SHOWN = "brd_show.jsonl"
ENTITIES = ["Beta root", "Beta child", "Epic", "Story", "Task", "Done step", "Waiting", "Open bug", "Closed bug", "Notes"]
NONE_REMOVED = {"cards": 0, "issues": 0, "documents": 0, "comments": 0}


def _substituted(alpha: Path, beta: Path) -> str:
    text = (FIXTURES / EXPORT).read_text(encoding="utf-8")
    return text.replace('"@ALPHA_ROOT@"', json.dumps(str(alpha))).replace('"@BETA_ROOT@"', json.dumps(str(beta)))


def _board(base: Path) -> tuple[Path, Path, Path]:
    alpha, beta = base / "alpha", base / "beta"
    alpha.mkdir(parents=True)
    beta.mkdir()
    snapshot = base / EXPORT
    snapshot.write_text(_substituted(alpha, beta), encoding="utf-8")
    return snapshot, alpha, beta


def _shown() -> list[str]:
    return (FIXTURES / SHOWN).read_text(encoding="utf-8").splitlines(keepends=True)


def _away(base: Path, monkeypatch) -> Path:
    folder = base / "away"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return folder


def _imported(client, snapshot: Path) -> dict:
    result = client(["import", str(snapshot)])
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (0, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"]) == (["ok", "data"], True)
    return document["data"]


def _report(snapshot: Path) -> dict:
    beta, alpha = (entry["project"] for entry in json.loads(snapshot.read_text(encoding="utf-8"))["data"]["projects"])
    return {"imported": 10, "cards": 7, "issues": 2, "documents": 1, "comments": 2, "projects": [
        {"project": beta, "registered": True, "imported": 2, "cards": 2, "issues": 0, "documents": 0, "comments": 0,
         "removed": NONE_REMOVED},
        {"project": alpha, "registered": True, "imported": 8, "cards": 5, "issues": 2, "documents": 1, "comments": 2,
         "removed": NONE_REMOVED}], "not_found_edges": 1}


@pytest.mark.parametrize("folder", [
    pytest.param("plain", id="a-plain-temporary-folder"),
    pytest.param('a "quoted" \\ folder', id="a-folder-whose-name-json-escapes"),
])
def test_a_brd_export_all_snapshot_imports_into_an_empty_store_and_exports_back_byte_for_byte(client, tmp_path: Path, monkeypatch,
                                                                                               folder: str):
    snapshot, alpha, beta = _board(tmp_path / folder)
    _away(tmp_path / folder, monkeypatch)
    report = _imported(client, snapshot)
    first, second = client(["export", "--all"]), client(["export", "--all"])
    assert (report, [entry["project"]["root_path"] for entry in report["projects"]]) == (_report(snapshot), [str(beta), str(alpha)])
    assert (first.exit_code, first.stderr, first.stdout, second.exit_code, second.stderr, second.stdout) == (
        0, "", _substituted(alpha, beta), 0, "", _substituted(alpha, beta))


@pytest.mark.parametrize("index, title", [
    pytest.param(index, title, id=title.lower().replace(" ", "-")) for index, title in enumerate(ENTITIES)])
def test_each_entity_shows_what_brd_showed_after_the_import(client, tmp_path: Path, monkeypatch, index: int, title: str):
    snapshot, alpha, _ = _board(tmp_path)
    _imported(client, snapshot)
    line = _shown()[index]
    entity = json.loads(line)["data"]
    monkeypatch.chdir(alpha)
    result = client(["show", entity["id"]])
    assert (entity["title"], result.exit_code, result.stderr, result.stdout) == (title, 0, "", line)


def test_show_reads_the_same_from_the_beta_root_before_and_after_an_export(client, tmp_path: Path, monkeypatch):
    snapshot, _, beta = _board(tmp_path)
    _imported(client, snapshot)
    lines = _shown()
    ids = [json.loads(line)["data"]["id"] for line in lines]
    monkeypatch.chdir(beta)
    before = [client(["show", entity]).stdout for entity in ids]
    exported = client(["export", "--all"])
    after = [client(["show", entity]).stdout for entity in ids]
    assert (len(lines), exported.exit_code, before, after) == (len(ENTITIES), 0, lines, lines)
