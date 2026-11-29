import json
from dataclasses import dataclass
from pathlib import Path

import pytest

SIDES = ("alpha", "bravo")
MARKERS = {"alpha": "ALPHAMARK", "bravo": "BRAVOMARK"}
CWDS = {"root": Path("."), "sub/deeper": Path("sub/deeper")}
MODES = {"json": [], "pretty": ["--pretty"]}


@dataclass(frozen=True)
class Side:
    marker: str
    root: Path
    project: str
    story: str
    task_one: str
    task_two: str
    issue: str
    doc: str
    comment: str

    @property
    def tag(self) -> str:
        return f"{self.marker.lower()}-tag"

    @property
    def ids(self) -> set[str]:
        return {self.project, self.story, self.task_one, self.task_two, self.issue, self.doc, self.comment}


def _data(result) -> object:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (0, "", 1), result.output
    document = json.loads(result.stdout)
    assert (list(document), document["ok"]) == (["ok", "data"], True)
    return document["data"]


def _nodes(nodes: list[dict]) -> list[dict]:
    return [each for node in nodes for each in [node, *_nodes(node["children"])]]


def _seed(client, name: str, root: Path, monkeypatch) -> Side:
    marker = MARKERS[name]
    root.mkdir()
    monkeypatch.chdir(root)
    project = _data(client(["init"]))["id"]
    (root / "docs").mkdir()
    (root / "docs" / "notes.md").write_text(f"# {marker} notes\n\nSee [[plan]].\n", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/notes.md", "--title", f"{marker} notes", "--tag", f"{marker.lower()}-tag"]))["id"]
    story = _data(client(["add", "--title", f"{marker} story"]))["id"]
    one = _data(client(["add", "--title", f"{marker} task one", "--parent", story,
                        "--description", f"{marker} task links [[notes]]"]))["id"]
    two = _data(client(["add", "--title", f"{marker} task two", "--parent", story, "--blocked-by", one]))["id"]
    issue = _data(client(["issue", "open", "--title", f"{marker} bug", "--body", f"{marker} bug about [[notes]]", "--blocks", two]))["id"]
    comment = _data(client(["comment", "add", one, f"{marker} comment on [[notes]]", "--author", f"{marker}-author"]))["id"]
    _data(client(["ref", "add", one, issue]))
    (root / "sub" / "deeper").mkdir(parents=True)
    return Side(marker, root, project, story, one, two, issue, doc, comment)


def _seeded(client, side: Side, monkeypatch) -> tuple:
    monkeypatch.chdir(side.root)
    [entry] = _data(client(["export"]))["projects"]
    shown = _data(client(["show", side.task_one]))
    return (entry["project"]["id"], len(_nodes(entry["cards"])), [item["id"] for item in entry["issues"]],
            [item["id"] for item in entry["documents"]], [item["id"] for item in entry["comments"]], entry["tags"], entry["refs"],
            side.doc in {ref["id"] for ref in shown["refs"]})


def _board(client, tmp_path: Path, monkeypatch) -> dict[str, Side]:
    sides = {name: _seed(client, name, tmp_path / name, monkeypatch) for name in SIDES}
    assert [_seeded(client, side, monkeypatch) for side in sides.values()] == [
        (side.project, 3, [side.issue], [side.doc], [side.comment], [{"entity_id": side.doc, "tag": side.tag}],
         [{"src_id": side.task_one, "dst_id": side.issue, "origin": "explicit"}], True) for side in sides.values()]
    return sides


def _other(sides: dict[str, Side], name: str) -> Side:
    return sides["bravo" if name == "alpha" else "alpha"]


def _leaks(out: str, other: Side, exempt: frozenset[str] = frozenset()) -> list[str]:
    found = [other.marker] if other.marker.lower() in out.lower() else []
    return found + sorted(each for each in other.ids - exempt if each in out)


def _guarded(client, me: Side, other: Side, cwd: str, mode: str, build, monkeypatch) -> bool:
    monkeypatch.chdir(me.root / CWDS[cwd])
    result = client([*build(me), *MODES[mode]])
    return (result.exit_code, me.marker.lower() in result.stdout.lower(), _leaks(result.stdout, other)) == (0, True, [])


@pytest.mark.parametrize("command, build", [
    pytest.param("list", lambda s: ["list"], id="list (brd test_cli_leak_guard.py:136)"),
    pytest.param("list-status", lambda s: ["list", "--status", "todo"], id="list-status (brd test_cli_leak_guard.py:137)"),
    pytest.param("list-parent", lambda s: ["list", "--parent", s.story], id="list-parent (brd test_cli_leak_guard.py:138)"),
    pytest.param("next", lambda s: ["next"], id="next (brd test_cli_leak_guard.py:139)"),
    pytest.param("next-parent", lambda s: ["next", "--parent", s.story], id="next-parent (brd test_cli_leak_guard.py:140)"),
    pytest.param("tree", lambda s: ["tree"], id="tree (brd test_cli_leak_guard.py:141)"),
    pytest.param("tree-root", lambda s: ["tree", s.story], id="tree-root (brd test_cli_leak_guard.py:142)"),
    pytest.param("issue-list", lambda s: ["issue", "list"], id="issue-list (brd test_cli_leak_guard.py:143)"),
    pytest.param("doc-list", lambda s: ["doc", "list"], id="doc-list (brd test_cli_leak_guard.py:144)"),
    pytest.param("doc-list-tag", lambda s: ["doc", "list", "--tag", s.tag], id="doc-list-tag (brd test_cli_leak_guard.py:145)"),
    pytest.param("tag-counts", lambda s: ["tag", "list"], id="tag-counts (brd test_cli_leak_guard.py:146)"),
    pytest.param("tag-list", lambda s: ["tag", "list", s.doc], id="tag-list (brd test_cli_leak_guard.py:147)"),
    pytest.param("comment-list", lambda s: ["comment", "list", s.task_one], id="comment-list (brd test_cli_leak_guard.py:148)"),
    pytest.param("show-card", lambda s: ["show", s.task_one], id="show-card (brd test_cli_leak_guard.py:149)"),
    pytest.param("show-issue", lambda s: ["show", s.issue], id="show-issue (brd test_cli_leak_guard.py:150)"),
    pytest.param("show-doc", lambda s: ["show", s.doc], id="show-doc (brd test_cli_leak_guard.py:151)"),
    pytest.param("export", lambda s: ["export"], id="export (brd test_cli_leak_guard.py:152)"),
])
def test_nothing_from_the_other_project_leaks(client, tmp_path: Path, monkeypatch, command, build):
    sides = _board(client, tmp_path, monkeypatch)
    failing = [f"{command} from {side} at {cwd} ({mode})" for side in SIDES for cwd in CWDS for mode in MODES
               if not _guarded(client, sides[side], _other(sides, side), cwd, mode, build, monkeypatch)]
    assert failing == []


def _refused_cleanly(client, me: Side, other: Side, mode: str, build, error: str | None, monkeypatch) -> bool:
    monkeypatch.chdir(me.root)
    args = build(other)
    result = client([*args, *MODES[mode]])
    if error is None:
        answered = result.exit_code == 0 and (mode == "pretty" or json.loads(result.stdout) == {"ok": True, "data": []})
    else:
        answered = result.exit_code == 1 and (result.stdout.startswith(f"Error ({error}): ") if mode == "pretty"
                                              else json.loads(result.stdout)["error"]["type"] == error)
    return answered and _leaks(result.stdout, other, frozenset({other.project, *args})) == []


@pytest.mark.parametrize("command, build, error", [
    pytest.param("list-parent-foreign", lambda o: ["list", "--parent", o.story], None,
                 id="list-parent-foreign (brd test_cli_leak_guard.py:178)"),
    pytest.param("next-parent-foreign", lambda o: ["next", "--parent", o.story], "CardNotFoundError",
                 id="next-parent-foreign (brd test_cli_leak_guard.py:179)"),
    pytest.param("tree-root-foreign", lambda o: ["tree", o.story], "CardNotFoundError",
                 id="tree-root-foreign (brd test_cli_leak_guard.py:180)"),
    pytest.param("comment-list-foreign", lambda o: ["comment", "list", o.task_one], "CardNotFoundError",
                 id="comment-list-foreign (brd test_cli_leak_guard.py:181)"),
    pytest.param("tag-list-foreign", lambda o: ["tag", "list", o.doc], "DocumentNotFoundError",
                 id="tag-list-foreign (brd test_cli_leak_guard.py:182)"),
])
def test_a_foreign_id_reveals_no_foreign_content(client, tmp_path: Path, monkeypatch, command, build, error):
    sides = _board(client, tmp_path, monkeypatch)
    failing = [f"{command} from {side} at root ({mode})" for side in SIDES for mode in MODES
               if not _refused_cleanly(client, sides[side], _other(sides, side), mode, build, error, monkeypatch)]
    assert failing == []
