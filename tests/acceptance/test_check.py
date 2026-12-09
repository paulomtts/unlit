import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

SUBTASKS = ("First subtask", "Second subtask", "Third subtask", "Fourth subtask")
"""The subtasks of the one story of the shape board, in the order a chain blocks them."""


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


def tree(folder: Path) -> dict[str, bytes | None]:
    """Every path under `folder` with a file's bytes, a SQLite shared-memory file's left out."""
    return {
        str(path.relative_to(folder)): path.read_bytes() if path.is_file() and not path.name.endswith("-shm") else None
        for path in sorted(folder.rglob("*"))
    }


def init(app: App) -> None:
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0


def add(app: App, title: str, parent: str | None = None) -> str:
    code, envelope = invoke(app, "add", "--title", title, *([] if parent is None else ["--parent", parent]))
    assert code == 0
    return envelope["data"]["id"]


def block(app: App, dependent: str, blocker: str) -> None:
    assert invoke(app, "block", dependent, "--by", blocker)[0] == 0


def finish(app: App, card: str) -> None:
    assert invoke(app, "update", card, "--status", "done")[0] == 0


def milestone(app: App, title: str, subtasks: tuple[str, ...], chained: bool) -> str:
    """Add the milestone `title`, one story under it and `subtasks` under the story, each blocked by the one before
    when `chained`; the milestone's id."""
    root = add(app, title)
    story = add(app, f"{title} story", root)
    ids = [add(app, f"{title} {name}", story) for name in subtasks]
    if chained:
        for blocker, dependent in zip(ids, ids[1:], strict=False):
            block(app, dependent, blocker)
    return root


def test_a_check_of_an_unchained_milestone_prints_the_dry_runs_refusal_and_creates_nothing(app: App, repo: Path) -> None:
    init(app)
    milestone(app, "Shape milestone", SUBTASKS, chained=False)
    before = tree(app.settings.data_dir)

    code, envelope = invoke(app, "check", "Shape milestone", "--repo-dir", str(repo))

    written = ((app.settings.data_dir / "runs.db").exists(), tree(app.settings.data_dir))
    dry = invoke(app, "run", "--milestone", "Shape milestone", "--branch-prefix", "m5", "--base-branch", "main",
                 "--dry-run", "--repo-dir", str(repo))
    assert (code, envelope, envelope["error"]["type"]) == (3, dry[1], "CardShapeError")
    assert (dry[0], written) == (3, (False, before))


def test_a_check_of_a_chained_milestone_passes(app: App, repo: Path) -> None:
    init(app)
    root = milestone(app, "Shape milestone", SUBTASKS, chained=True)

    code, envelope = invoke(app, "check", "Shape milestone", "--repo-dir", str(repo))

    assert (code, envelope) == (
        0, {"data": {"milestones": [{"milestone_id": root, "title": "Shape milestone"}]}, "ok": True},
    )


def test_a_check_with_no_name_names_every_misshapen_open_milestone(app: App, repo: Path) -> None:
    init(app)
    pair = ("one", "two")
    first = milestone(app, "First", pair, chained=False)
    second = milestone(app, "Second", pair, chained=False)
    block(app, second, first)
    chained = milestone(app, "Chained", pair, chained=True)
    finished = milestone(app, "Finished", pair, chained=False)
    finish(app, finished)
    named = [invoke(app, "check", name, "--repo-dir", str(repo))[1]["error"]["message"] for name in ("First", "Second")]

    code, envelope = invoke(app, "check", "--repo-dir", str(repo))

    message = envelope["error"]["message"]
    assert (code, envelope["ok"], envelope["error"]["type"], message) == (3, False, "CardShapeError", "\n".join(named))
    assert (first in named[0], second in named[1], chained in message, finished in message) == (True, True, False, False)


@pytest.mark.parametrize("seeded", [
    pytest.param(False, id="empty board"),
    pytest.param(True, id="a finished misshapen milestone"),
])
def test_a_check_of_a_board_with_no_open_milestone_passes(app: App, repo: Path, seeded: bool) -> None:
    init(app)
    if seeded:
        finish(app, milestone(app, "Finished", ("one", "two"), chained=False))

    code, envelope = invoke(app, "check", "--repo-dir", str(repo))

    assert (code, envelope) == (0, {"data": {"milestones": []}, "ok": True})
