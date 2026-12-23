import json
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "README.md").write_text("base\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", "base")
    monkeypatch.chdir(root)
    return root


@pytest.fixture
def app(tmp_path: Path) -> App:
    return build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))


def invoke(app: App, *args: str) -> tuple[int, dict]:
    result = CliRunner().invoke(app.cli, list(args), obj=app)
    return result.exit_code, json.loads(result.stdout)


def init(app: App) -> None:
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0


def add(app: App, title: str, parent: str | None = None) -> str:
    code, envelope = invoke(app, "add", "--title", title, *([] if parent is None else ["--parent", parent]))
    assert code == 0
    return envelope["data"]["id"]


def block(app: App, dependent: str, blocker: str) -> None:
    assert invoke(app, "block", dependent, "--by", blocker)[0] == 0


def card(key: str, parent: str | None, blocked_by: tuple[str, ...] = ()) -> dict:
    """A milestone or story card of a proposal: key `key`, title `Card <key>`, under `parent`."""
    return {"key": key, "title": f"Card {key}", "description": f"What {key} does.", "parent": parent,
            "blocked_by": list(blocked_by)}


def subtask(key: str, parent: str, blocked_by: tuple[str, ...] = ()) -> dict:
    """A subtask card that no rule but STRUCTURE can fault: one file of its own, 50 lines, kind behavior."""
    return card(key, parent, blocked_by) | {"files": [f"unlit/{key}.py"], "est_lines": 50, "kind": "behavior",
                                            "spec_refs": []}


def story(key: str, blocked_by: tuple[str, ...] = ()) -> list[dict]:
    """The story `key` under the milestone `m`, then its subtasks `<key>1` and `<key>2`, the second blocked by the first."""
    return [card(key, "m", blocked_by), subtask(f"{key}1", key), subtask(f"{key}2", key, (f"{key}1",))]


def proposal(*cards: dict) -> dict:
    """A proposal file's document with slug `x`, the given cards in order, and no requirement."""
    return {"slug": "x", "spec": "docs/spec.md", "requirements": [], "cards": list(cards)}


def write(path: Path, document: dict) -> str:
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def ids(nodes: list[dict]) -> set[str]:
    """Every card id in a `tree` answer's data, children included."""
    return {node["id"] for node in nodes}.union(*(ids(node["children"]) for node in nodes))


ONE_STORY = proposal(card("m", None), card("s", "m"), subtask("t1", "s"), subtask("t2", "s", ("t1",)),
                     subtask("t3", "s", ("t2",)))
A_THEN_B_BESIDE_C = proposal(card("m", None), *story("a"), *story("b", ("a",)), *story("c"))
DIAMOND = proposal(card("m", None), *story("a"), *story("b", ("a",)), *story("c", ("a",)), *story("d", ("b", "c")))


@pytest.mark.parametrize("document", [
    pytest.param(ONE_STORY, id="one-story-three-chained"),
    pytest.param(A_THEN_B_BESIDE_C, id="a-then-b-beside-c"),
    pytest.param(DIAMOND, id="diamond"),
])
def test_a_file_the_check_accepts_passes_unlit_check_once_applied(app: App, repo: Path, tmp_path: Path,
                                                                  document: dict) -> None:
    init(app)
    path = write(tmp_path / "proposal.json", document)

    checked = invoke(app, "plan", "check", path)
    applied = invoke(app, "plan", "apply", path, "--repo-dir", str(repo))
    shape = invoke(app, "check", applied[1]["data"]["milestone_id"], "--repo-dir", str(repo))

    assert (checked[0], checked[1]["data"]["findings"]) == (0, [])
    assert (applied[0], applied[1]["data"]["check"]) == (0, "passed")
    assert shape == (0, {"ok": True, "data": {"milestones": [
        {"milestone_id": applied[1]["data"]["milestone_id"], "title": "Card m"}]}})


def subtasks_not_chained(app: App) -> str:
    root = add(app, "Hand milestone")
    parent = add(app, "Hand story", root)
    add(app, "Hand first", parent)
    add(app, "Hand second", parent)
    return root


def card_under_a_subtask(app: App) -> str:
    root = add(app, "Hand milestone")
    leaf = add(app, "Hand subtask", add(app, "Hand story", root))
    add(app, "Hand card", leaf)
    return root


def story_without_subtask(app: App) -> str:
    root = add(app, "Hand milestone")
    add(app, "Hand subtask", add(app, "Hand story", root))
    add(app, "Hand bare story", root)
    return root


@pytest.mark.parametrize("build, document, path", [
    pytest.param(subtasks_not_chained,
                 proposal(card("m", None), card("s", "m"), subtask("t1", "s"), subtask("t2", "s")),
                 "cards[3].blocked_by", id="subtasks-not-chained"),
    pytest.param(card_under_a_subtask,
                 proposal(card("m", None), card("s", "m"), subtask("t1", "s"), card("c", "t1")),
                 "cards[3].parent", id="card-under-a-subtask"),
    pytest.param(story_without_subtask,
                 proposal(card("m", None), card("a", "m"), card("b", "m"), subtask("a1", "a")),
                 "cards[2]", id="story-without-subtask"),
])
def test_a_shape_unlit_check_refuses_is_a_structure_finding_as_a_file(
        app: App, repo: Path, tmp_path: Path, build: Callable[[App], str], document: dict, path: str) -> None:
    init(app)
    hand = build(app)
    file = write(tmp_path / "proposal.json", document)
    before = ids(invoke(app, "tree")[1]["data"])

    refused = invoke(app, "check", hand, "--repo-dir", str(repo))
    checked = invoke(app, "plan", "check", file)
    applied = invoke(app, "plan", "apply", file, "--repo-dir", str(repo))

    assert (refused[0], refused[1]["error"]["type"]) == (3, "CardShapeError")
    assert (checked[0], checked[1]["error"]["type"]) == (1, "ProposalInvalid")
    assert [(f["rule"], f["path"]) for f in checked[1]["error"]["findings"]] == [("STRUCTURE", path)]
    assert (applied[0], applied[1]["error"]["type"]) == (1, "ProposalInvalid")
    assert ids(invoke(app, "tree")[1]["data"]) == before


def test_the_same_file_twice_creates_nothing_the_second_time(app: App, repo: Path, tmp_path: Path) -> None:
    init(app)
    path = write(tmp_path / "proposal.json", A_THEN_B_BESIDE_C)
    first = invoke(app, "plan", "apply", path, "--repo-dir", str(repo))[1]["data"]
    between = invoke(app, "tree")

    code, envelope = invoke(app, "plan", "apply", path, "--repo-dir", str(repo))

    second = envelope["data"]
    assert (code, second["created"], second["blocked"], second["check"]) == (0, [], [], "passed")
    assert (second["milestone_id"], set(second["kept"])) == (first["milestone_id"], set(first["created"]))
    assert invoke(app, "tree") == between


def test_a_dry_run_leaves_the_board_empty(app: App, repo: Path, tmp_path: Path) -> None:
    init(app)
    path = write(tmp_path / "proposal.json", A_THEN_B_BESIDE_C)

    code, envelope = invoke(app, "plan", "apply", path, "--dry-run")

    data = envelope["data"]
    keys = ["m", "a", "b", "c", "a1", "a2", "b1", "b2", "c1", "c2"]
    assert (code, [each["key"] for each in data["would_create"]], data["kept"], data["unplanned"]) == (0, keys, [], [])
    assert invoke(app, "tree") == (0, {"ok": True, "data": []})


def test_a_file_edited_by_hand(app: App, repo: Path, tmp_path: Path) -> None:
    init(app)
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(ONE_STORY)[:-1] + ",}", encoding="utf-8")
    malformed = invoke(app, "plan", "check", str(broken))
    refused = invoke(app, "plan", "apply", str(broken), "--repo-dir", str(repo))
    assert (malformed[0], malformed[1]["error"]["type"]) == (1, "ProposalMalformed")
    assert [p["path"] for p in malformed[1]["error"]["problems"]] == ["$"]
    assert (refused[0], refused[1]["error"]["type"]) == (1, "ProposalMalformed")
    missing = invoke(app, "plan", "apply", str(tmp_path / "missing.json"), "--repo-dir", str(repo))
    assert (missing[0], missing[1]["error"]["type"]) == (1, "ProposalUnreadable")
    assert invoke(app, "tree")[1]["data"] == []

    path = tmp_path / "proposal.json"
    assert invoke(app, "plan", "apply", write(path, ONE_STORY), "--repo-dir", str(repo))[0] == 0
    before = ids(invoke(app, "tree")[1]["data"])
    renamed = proposal(*ONE_STORY["cards"][:4], subtask("t3b", "s", ("t2",)) | {"title": "Card t3"})
    write(path, renamed)

    preview = invoke(app, "plan", "apply", str(path), "--repo-dir", str(repo), "--dry-run")[1]["data"]
    code, envelope = invoke(app, "plan", "apply", str(path), "--repo-dir", str(repo))

    after = ids(invoke(app, "tree")[1]["data"])
    assert ([each["key"] for each in preview["would_create"]], preview["unplanned"]) == (["t3b"], ["x/t3"])
    assert (code, envelope["error"]["type"], envelope["error"]["created"]) == (1, "CardShapeError", ["x/t3b"])
    assert (before <= after, len(after - before)) == (True, 1)


def test_plan_check_needs_no_project(app: App, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    monkeypatch.chdir(plain)
    write(plain / "proposal.json", ONE_STORY)

    code, envelope = invoke(app, "plan", "check", "proposal.json")

    assert (code, envelope["data"]["findings"], app.settings.data_dir.exists()) == (0, [], False)


def test_a_subtask_moved_to_another_story_is_refused_and_nothing_is_written(app: App, repo: Path,
                                                                             tmp_path: Path) -> None:
    init(app)
    path = tmp_path / "proposal.json"
    first = proposal(card("m", None), card("a", "m"), subtask("a1", "a"), subtask("a2", "a", ("a1",)),
                     card("b", "m", ("a",)), subtask("b1", "b"))
    assert invoke(app, "plan", "apply", write(path, first), "--repo-dir", str(repo))[0] == 0
    before = invoke(app, "tree")
    write(path, proposal(card("m", None), card("a", "m"), subtask("a2", "a"), card("b", "m", ("a",)), subtask("b1", "b"),
                         subtask("a1", "b", ("b1",))))

    checked = invoke(app, "plan", "check", str(path))
    code, envelope = invoke(app, "plan", "apply", str(path), "--repo-dir", str(repo))

    assert (checked[0], checked[1]["data"]["findings"]) == (0, [])
    assert (code, envelope["error"]) == (1, {
        "type": "PlanBoardRefused", "created": [],
        "message": "x/a1 moved: on the board it is not below x/b as the file says; fix it by hand"})
    assert invoke(app, "tree") == before


def test_a_reused_slug_is_refused_and_the_old_milestone_gets_no_card(app: App, repo: Path, tmp_path: Path) -> None:
    init(app)
    path = tmp_path / "proposal.json"
    assert invoke(app, "plan", "apply", write(path, ONE_STORY), "--repo-dir", str(repo))[0] == 0
    before = invoke(app, "tree")
    write(path, proposal(card("m2", None), card("s", "m2"), subtask("t1", "s"), subtask("t9", "s", ("t1",))))

    code, envelope = invoke(app, "plan", "apply", str(path), "--repo-dir", str(repo))

    assert (code, envelope["error"]["type"], envelope["error"]["created"]) == (1, "PlanBoardRefused", [])
    assert envelope["error"]["message"] == ("x/s moved: on the board it is not below x/m2 as the file says; fix it by "
                                            "hand")
    assert invoke(app, "tree") == before


def test_an_edge_the_file_reverses_is_refused_by_plan_key_until_unblocked(app: App, repo: Path, tmp_path: Path) -> None:
    init(app)
    path = tmp_path / "proposal.json"
    data = invoke(app, "plan", "apply", write(path, proposal(card("m", None), *story("a"), *story("b", ("a",)))),
                  "--repo-dir", str(repo))[1]["data"]
    nodes = {node["title"]: node for node in invoke(app, "tree")[1]["data"][0]["children"]}
    a, b = nodes["Card a"]["id"], nodes["Card b"]["id"]
    assert data["check"] == "passed"
    write(path, proposal(card("m", None), *story("b"), *story("a", ("b",))))

    refused = invoke(app, "plan", "apply", str(path), "--repo-dir", str(repo))
    assert invoke(app, "unblock", b, "--by", a)[0] == 0
    applied = invoke(app, "plan", "apply", str(path), "--repo-dir", str(repo))

    assert (refused[0], refused[1]["error"]["type"], refused[1]["error"]["created"]) == (1, "PlanBoardRefused", [])
    assert refused[1]["error"]["message"] == (
        "x/a blocked by x/b would close a loop with x/b blocked by x/a on the board, which the file does not have; "
        "remove it with `unlit unblock` first")
    assert (applied[0], applied[1]["data"]["blocked"], applied[1]["data"]["check"]) == (
        0, [{"key": "x/a", "by": "x/b"}], "passed")
