import hashlib
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

UNKNOWN = "20261204T090000Z-00000000"
HANG_GUARD = 30.0
"""How long a test waits on a pipe or a child before it calls the test broken; never compared with a duration."""

_HOLDER = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from unlit.bootstrap.app import build_app
    from unlit.bootstrap.settings import Settings
    from unlit.modules.runstore.contract import HoldRun, RecordRun, ReleaseRun, RunHeld
    app = build_app(Settings.from_env({"XDG_DATA_HOME": sys.argv[1]}))
    repo, run_id, stays = Path(sys.argv[2]), sys.argv[3], sys.argv[4] == "live"
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    app.runstore.record_run(RecordRun({
        "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m5",
        "status": "started", "started_at": "2026-12-04T09:00:00Z",
    }))
    print("held", flush=True)
    if stays:
        sys.stdin.read()
    app.runstore.release_run(ReleaseRun(held.token))
    """
)


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)


def holder(app: App, repo: Path, mode: str) -> subprocess.Popen[str]:
    process = subprocess.Popen(
        [sys.executable, "-c", _HOLDER, str(app.settings.data_dir.parent), str(repo), UNKNOWN, mode],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    assert process.stdout is not None
    assert process.stdout.readline() == "held\n", process.communicate(timeout=HANG_GUARD)[1]
    return process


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


def seeded(app: App) -> dict[str, str]:
    ids: dict[str, str] = {}
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
    for name, parent in (("Milestone 5", None), ("Story 1", "Milestone 5"), ("Subtask 1", "Story 1")):
        args = ["add", "--title", name] + ([] if parent is None else ["--parent", ids[parent]])
        ids[name] = invoke(app, *args)[1]["data"]["id"]
    return ids


@pytest.mark.parametrize("args", [
    pytest.param(("pause", UNKNOWN), id="pause"),
    pytest.param(("cancel", UNKNOWN), id="cancel"),
    pytest.param(("reset", UNKNOWN), id="reset"),
    pytest.param(("resume", UNKNOWN, "--verify", "git rev-parse --verify HEAD"), id="resume"),
])
def test_an_unknown_run_is_refused_with_its_envelope(app: App, repo: Path, args: tuple[str, ...]) -> None:
    code, envelope = invoke(app, *args, "--repo-dir", str(repo))
    assert (code, envelope["ok"], envelope["error"]["type"]) == (3, False, "UnknownRunError")


def test_a_run_in_a_folder_that_is_no_repository_is_refused(app: App, repo: Path, tmp_path: Path) -> None:
    code, envelope = invoke(app, "run", "--card", "c1", "--branch-prefix", "m5", "--repo-dir", str(tmp_path / "nowhere"),
                            "--verify", "git rev-parse --verify HEAD")
    assert (code, envelope["error"]["type"]) == (3, "RepoDirError")


def test_a_reset_of_a_live_run_is_refused(app: App, repo: Path) -> None:
    holding = holder(app, repo, "live")
    try:
        code, envelope = invoke(app, "reset", UNKNOWN, "--repo-dir", str(repo))
    finally:
        holding.communicate(timeout=HANG_GUARD)
    assert (code, envelope["error"]["type"]) == (3, "RunIsLiveError")


def test_a_dry_run_of_a_story_previews_it_and_writes_no_run(app: App, repo: Path) -> None:
    seeded(app)
    code, envelope = invoke(app, "run", "--story", "Story 1", "--branch-prefix", "m5", "--dry-run", "--repo-dir", str(repo))
    _, runs = invoke(app, "runs", "--repo-dir", str(repo))
    assert (code, envelope["ok"], runs["data"]["runs"]) == (0, True, [])


def tree(folder: Path) -> dict[str, bytes | None]:
    """Every path under `folder` with a file's bytes, a SQLite shared-memory file's left out."""
    return {
        str(path.relative_to(folder)): path.read_bytes() if path.is_file() and not path.name.endswith("-shm") else None
        for path in sorted(folder.rglob("*"))
    }


@pytest.mark.parametrize("recorded", [
    pytest.param(False, id="no run database"),
    pytest.param(True, id="a run database holding another repository's run"),
])
def test_a_milestone_dry_run_of_a_repository_never_recorded_creates_nothing(
    app: App, repo: Path, tmp_path: Path, recorded: bool,
) -> None:
    seeded(app)
    if recorded:
        other = tmp_path / "other"
        other.mkdir()
        holder(app, other, "released").communicate(timeout=HANG_GUARD)
    before = tree(app.settings.data_dir)

    code, envelope = invoke(app, "run", "--milestone", "Milestone 5", "--branch-prefix", "m5", "--base-branch", "main",
                            "--dry-run", "--repo-dir", str(repo))

    assert ((app.settings.data_dir / "runs.db").exists(), code, envelope["ok"], tree(app.settings.data_dir)) == (
        recorded, 0, True, before,
    )


@pytest.mark.parametrize("args", [
    pytest.param(("pause", UNKNOWN), id="pause"),
    pytest.param(("cancel", UNKNOWN), id="cancel"),
    pytest.param(("reset", UNKNOWN), id="reset"),
    pytest.param(("resume", UNKNOWN, "--verify", "git rev-parse --verify HEAD"), id="resume"),
])
def test_another_repositorys_run_is_unknown_and_nothing_is_written(
    app: App, repo: Path, tmp_path: Path, args: tuple[str, ...],
) -> None:
    other = tmp_path / "other"
    other.mkdir()
    holder(app, other, "released").communicate(timeout=HANG_GUARD)
    before = tree(app.settings.data_dir)

    code, envelope = invoke(app, *args, "--repo-dir", str(repo))

    assert (code, envelope["error"]["type"], tree(app.settings.data_dir)) == (3, "UnknownRunError", before)
    assert f"run {UNKNOWN!r} is not in the projection" in envelope["error"]["message"]


def test_a_milestone_dry_run_orders_the_real_board_by_its_blockers(app: App, repo: Path) -> None:
    ids: dict[str, str] = {}
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
    for name, parent in (
        ("census", None), ("docs", "census"), ("writer", "census"), ("quoting", "writer"), ("rows", "writer"),
        ("examples", "docs"), ("usage", "docs"),
    ):
        args = ["add", "--title", name] + ([] if parent is None else ["--parent", ids[parent]])
        ids[name] = invoke(app, *args)[1]["data"]["id"]
    for dependent, blocker in (("docs", "writer"), ("quoting", "rows"), ("examples", "usage")):
        invoke(app, "block", ids[dependent], "--by", ids[blocker])

    def planned() -> tuple:
        code, envelope = invoke(app, "run", "--milestone", "census", "--branch-prefix", "m7", "--base-branch", "main",
                                "--dry-run", "--repo-dir", str(repo))
        stories = [story for level in envelope["data"]["levels"] for story in level["stories"]]
        return (
            code,
            [(story["story"], [(each["id"], each["status"]) for each in story["subtasks"]]) for story in stories],
            [each["id"] for each in envelope["data"]["already_done"]],
        )

    untouched = planned()
    invoke(app, "update", ids["writer"], "--status", "in_progress")
    invoke(app, "update", ids["rows"], "--status", "done")
    started = planned()

    docs = (ids["docs"], [(ids["usage"], "todo"), (ids["examples"], "todo")])
    assert (untouched, started) == (
        (0, [(ids["writer"], [(ids["rows"], "todo"), (ids["quoting"], "todo")]), docs], []),
        (0, [(ids["writer"], [(ids["quoting"], "todo")]), docs], [ids["rows"]]),
    )


SHAPE_SUBTASKS = ("First subtask", "Second subtask", "Third subtask", "Fourth subtask")
"""The subtasks of the one story of the shape board, in the order a chain blocks them."""

SHAPE_TAIL = " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
"""How every card-shape refusal ends."""


def shape_board(app: App) -> dict[str, str]:
    """A board holding `Shape milestone`, its story `Shape story` and the four `SHAPE_SUBTASKS` under it, no edge
    between any two; the ids by title."""
    ids: dict[str, str] = {}
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
    rows = (("Shape milestone", None), ("Shape story", "Shape milestone"), *((name, "Shape story") for name in SHAPE_SUBTASKS))
    for name, parent in rows:
        args = ["add", "--title", name] + ([] if parent is None else ["--parent", ids[parent]])
        ids[name] = invoke(app, *args)[1]["data"]["id"]
    return ids


def chain(app: App, ids: dict[str, str]) -> None:
    """Block each of `SHAPE_SUBTASKS` by the one before it."""
    for blocker, dependent in zip(SHAPE_SUBTASKS, SHAPE_SUBTASKS[1:], strict=False):
        assert invoke(app, "block", ids[dependent], "--by", ids[blocker])[0] == 0


def shape_dry_run(app: App, repo: Path) -> tuple[int, dict]:
    return invoke(app, "run", "--milestone", "Shape milestone", "--branch-prefix", "m5", "--base-branch", "main",
                  "--dry-run", "--repo-dir", str(repo))


def test_a_milestone_dry_run_refuses_unchained_subtasks_and_creates_nothing(app: App, repo: Path) -> None:
    ids = shape_board(app)
    before = tree(app.settings.data_dir)

    code, envelope = shape_dry_run(app, repo)

    message = envelope["error"]["message"]
    assert (code, envelope["ok"], envelope["error"]["type"]) == (3, False, "CardShapeError")
    assert ((app.settings.data_dir / "runs.db").exists(), tree(app.settings.data_dir)) == (False, before)
    assert (
        message.startswith(f'card shape: milestone "Shape milestone" ({ids["Shape milestone"]}) has 3 problem(s) — '),
        message.endswith(SHAPE_TAIL),
        message.count("can run at the same time"),
        [name for name in SHAPE_SUBTASKS if ids[name] not in message],
    ) == (True, True, 3, [])


def test_a_card_run_of_a_story_is_refused_and_creates_nothing(app: App, repo: Path) -> None:
    ids = seeded(app)
    before = tree(app.settings.data_dir)

    code, envelope = invoke(app, "run", "--card", ids["Story 1"], "--branch-prefix", "m5", "--base-branch", "main",
                            "--isolation", "none", "--verify", "git rev-parse --verify HEAD", "--repo-dir", str(repo))

    assert (code, envelope["ok"], envelope["error"]["type"], envelope["error"]["message"]) == (
        3, False, "CardShapeError",
        f'card shape: card "Story 1" ({ids["Story 1"]}) is a story of milestone "Milestone 5" ({ids["Milestone 5"]}),'
        " not a subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a"
        " story for a parent",
    )
    assert ((app.settings.data_dir / "runs.db").exists(), tree(app.settings.data_dir)) == (False, before)


def test_a_milestone_dry_run_stacks_chained_subtasks_one_on_the_next(app: App, repo: Path) -> None:
    ids = shape_board(app)
    chain(app, ids)

    code, envelope = shape_dry_run(app, repo)

    levels = envelope["data"]["levels"]
    subtasks = [each for level in levels for story in level["stories"] for each in story["subtasks"]]
    assert (code, [[story["story"] for story in level["stories"]] for level in levels], [each["id"] for each in subtasks]) == (
        0, [[ids["Shape story"]]], [ids[name] for name in SHAPE_SUBTASKS],
    )
    assert [each["base"] for each in subtasks] == ["main", *(each["branch"] for each in subtasks[:-1])]


def test_a_pause_of_a_run_nobody_holds_is_refused_as_the_store_says(app: App, repo: Path) -> None:
    holder(app, repo, "dead").communicate(timeout=HANG_GUARD)
    code, envelope = invoke(app, "pause", UNKNOWN, "--repo-dir", str(repo))
    assert (code, envelope["ok"], envelope["error"]["type"]) == (3, False, "DeadRunError")


def test_a_board_log_of_a_symlinked_repo_dir_is_named_for_the_repository_it_links_to(repo: Path, tmp_path: Path) -> None:
    """The command runs as its own process: a detached run forks the process that starts it."""
    linked = tmp_path / "linked"
    linked.symlink_to(repo, target_is_directory=True)
    env = {**os.environ, "XDG_DATA_HOME": str(tmp_path / "data")}

    def unlit(*args: str) -> dict:
        completed = subprocess.run(
            [str(Path(sys.executable).with_name("unlit")), *args], cwd=repo, env=env, capture_output=True, text=True,
            stdin=subprocess.DEVNULL, timeout=HANG_GUARD,
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        return json.loads(completed.stdout)["data"]

    unlit("init")

    started = unlit("run", "--board", "--detach", "--isolation", "none", "--allow-no-verification",
                    "--repo-dir", str(linked))

    log = Path(started["log"])
    assert (log.stem.split("-")[-1], log.exists()) == (hashlib.sha256(str(repo.resolve()).encode()).hexdigest(), True)
