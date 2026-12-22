import dataclasses
import json
import re
import sqlite3
import subprocess
import sys
import textwrap
from contextlib import closing
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings


def _repo(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp / "repo").mkdir()


def _in_repo(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(tmp, monkeypatch)
    monkeypatch.chdir(tmp / "repo")


def _in_tmp(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(tmp, monkeypatch)
    monkeypatch.chdir(tmp)


def _home(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(tmp, monkeypatch)
    monkeypatch.setenv("HOME", str(tmp))


def _a_file(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp / "f").write_text("x", encoding="utf-8")


def _nothing(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    return None


def _newer_runs_db(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp / "data" / "unlit" / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA user_version = 1000")


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _scoped(run_id: str, folder: Path) -> dict[str, object]:
    return _refused("UnknownRunError", f"run {run_id!r} is not in the projection for {folder} (`unlit runs` lists the ones that are)")


def _none_recorded(folder: Path) -> dict[str, object]:
    return _refused(
        "UnknownRunError",
        f"no run has been recorded for {folder}, so there is no most recent run to report on; pass a run id or start one"
        " with `run --card`",
    )


def _machine_wide(run_id: str) -> dict[str, object]:
    return _refused("UnknownRunError", f"run {run_id!r} is not in the projection (`unlit runs --all-projects` lists the ones that are)")


def _not_a_folder(given: str, resolved: Path) -> dict[str, object]:
    return _refused("RepoDirError", f"--repo-dir {given!r} is not a directory (resolved to {resolved})")


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, args, pretty, expected", [
    pytest.param(_repo, lambda t: ["status", "run-x", "--repo-dir", str(t / "repo")], False,
                 lambda t: _scoped("run-x", t.resolve() / "repo"), id="unknown-in-project"),
    pytest.param(_repo, lambda t: ["status", "--repo-dir", str(t / "repo")], False,
                 lambda t: _none_recorded(t.resolve() / "repo"), id="no-run-in-project"),
    pytest.param(_nothing, lambda t: ["status", "run-x"], False, lambda t: _machine_wide("run-x"), id="unknown-machine-wide"),
    pytest.param(_in_repo, lambda t: ["status"], False, lambda t: _none_recorded(t.resolve() / "repo"),
                 id="no-arguments-from-an-empty-folder"),
    pytest.param(_in_tmp, lambda t: ["status", "run-x", "--repo-dir", "repo"], False,
                 lambda t: _scoped("run-x", t.resolve() / "repo"), id="relative-repo-dir"),
    pytest.param(_home, lambda t: ["status", "run-x", "--repo-dir", "~/repo"], False,
                 lambda t: _scoped("run-x", t.resolve() / "repo"), id="home-repo-dir"),
    pytest.param(_nothing, lambda t: ["status", "--repo-dir", str(t / "missing")], False,
                 lambda t: _not_a_folder(str(t / "missing"), t.resolve() / "missing"), id="repo-dir-missing"),
    pytest.param(_a_file, lambda t: ["status", "--repo-dir", str(t / "f")], False,
                 lambda t: _not_a_folder(str(t / "f"), t.resolve() / "f"), id="repo-dir-is-a-file"),
    pytest.param(_nothing, lambda t: ["status", "run-x", "--repo-dir", str(t / "missing")], False,
                 lambda t: _not_a_folder(str(t / "missing"), t.resolve() / "missing"), id="repo-dir-missing-with-run-id"),
    pytest.param(_nothing, lambda t: ["status", "run-x", "--pretty"], True, lambda t: _machine_wide("run-x"), id="pretty"),
    pytest.param(
        _newer_runs_db, lambda t: ["status", "run-x"], False,
        lambda t: _refused(
            "StoreSchemaError",
            f"{t / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
            " unlit is older than the database. Upgrade unlit; nothing has been changed",
        ),
        id="newer-runs-db",
    ),
])
def test_status(client, settings, tmp_path, monkeypatch, prepare, args, pretty, expected):
    prepare(tmp_path, monkeypatch)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    document = expected(tmp_path)
    printed = json.dumps(document, indent=2, sort_keys=True) if pretty else json.dumps(document, separators=(",", ":"), sort_keys=True)
    assert (result.exit_code, result.stdout) == (3, printed + "\n")
    assert set(json.loads(result.stdout)) == {"ok", "error"}
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)


HELP = (
    "Report one run as story / subtask / phase / attempt / state.",
    "With RUN_ID and no --repo-dir the run is found by id alone, whichever repository recorded it; with --repo-dir it must be"
    " that repository's.",
    "[RUN_ID]",
    "The run to report on. Defaults to the most recent.",
    "The repository whose projection is read (default: the current directory). Without it, a RUN_ID is looked up across"
    " every project.",
    "Indent the JSON envelope.",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_status_help_is_am_s_with_unlit(client):
    own, root = _flat(client(["status", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bstatus\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)


RUN_ID = "20261222T090000Z-00000000"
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
        "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m8",
        "status": "started", "started_at": "2026-12-22T09:00:00Z",
    }))
    if not stays:
        app.runstore.release_run(ReleaseRun(held.token))
    print("held", flush=True)
    sys.stdin.read()
    if stays:
        app.runstore.release_run(ReleaseRun(held.token))
    """
)

FIXED_MACHINE = 'version = 1\n[resources]\nmode = "fixed"\nagents_max = 3\ngates_max = 2\n'


def _governed(tmp: Path) -> Settings:
    """Settings over `tmp` with the governor on, its machine file in `tmp / "config"` and its host root `tmp / "host"`."""
    (tmp / "config").mkdir()
    (tmp / "config" / "config.toml").write_text(FIXED_MACHINE, encoding="utf-8")
    (tmp / "host").mkdir()
    (tmp / "repo").mkdir()
    return dataclasses.replace(
        Settings.from_env({"XDG_DATA_HOME": str(tmp / "data")}),
        resources=True, config_dir=tmp / "config", host_root=tmp / "host",
    )


def _status_while_held(tmp: Path, mode: str) -> tuple[int, dict]:
    """The exit code and envelope of `status RUN_ID --repo-dir tmp/repo` while a child process holds (`live`) or has
    held and released (`released`) the run's lease."""
    app = build_app(_governed(tmp))
    child = subprocess.Popen(
        [sys.executable, "-c", _HOLDER, str(tmp / "data"), str(tmp / "repo"), RUN_ID, mode],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        assert child.stdout is not None
        assert child.stdout.readline() == "held\n"
        result = CliRunner().invoke(app.cli, ["status", RUN_ID, "--repo-dir", str(tmp / "repo")], obj=app)
    finally:
        child.communicate(timeout=HANG_GUARD)
    return result.exit_code, json.loads(result.stdout)


def test_status_of_a_live_run_names_limits_and_running(tmp_path):
    code, envelope = _status_while_held(tmp_path, "live")
    data = envelope["data"]
    resources = data["resources"]
    assert (code, data["control"]["lease"]["live"]) == (0, True)
    assert (resources["mode"], resources["limits"], resources["running"]) == (
        "fixed", {"agent": 3, "gate": 2}, {"agent": 0, "gate": 0},
    )


def test_status_of_a_released_run_has_no_resources(tmp_path):
    code, envelope = _status_while_held(tmp_path, "released")
    assert (code, envelope["ok"], "resources" in envelope["data"]) == (0, True, False)
