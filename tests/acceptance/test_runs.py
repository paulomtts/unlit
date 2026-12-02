import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest


def _repo(tmp: Path) -> None:
    (tmp / "repo").mkdir()


def _a_file(tmp: Path) -> None:
    (tmp / "f").write_text("x", encoding="utf-8")


def _nothing(tmp: Path) -> None:
    return None


def _newer_runs_db(tmp: Path) -> None:
    path = tmp / "data" / "unlit" / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA user_version = 1000")


def _empty(tmp: Path) -> dict[str, object]:
    return {"ok": True, "data": {"runs": [], "as_of_seq": 0, "store_id": None}}


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _not_a_folder(given: str, resolved: Path) -> dict[str, object]:
    return _refused("RepoDirError", f"--repo-dir {given!r} is not a directory (resolved to {resolved})")


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, args, pretty, code, expected", [
    pytest.param(_repo, lambda t: ["runs", "--repo-dir", str(t / "repo")], False, 0, _empty, id="empty-project"),
    pytest.param(_nothing, lambda t: ["runs", "--all-projects"], False, 0, _empty, id="all-projects-no-database"),
    pytest.param(_nothing, lambda t: ["runs", "--all-projects", "--repo-dir", str(t / "missing")], False, 0, _empty,
                 id="all-projects-missing-repo-dir"),
    pytest.param(_nothing, lambda t: ["runs", "--limit", "0"], False, 3,
                 lambda t: _refused("CliError", "--limit must be at least 1, got 0"), id="limit-zero"),
    pytest.param(_nothing, lambda t: ["runs", "--before", "run-x"], False, 3,
                 lambda t: _refused("CliError", "--before requires --limit"), id="before-without-limit"),
    pytest.param(
        _repo, lambda t: ["runs", "--repo-dir", str(t / "repo"), "--limit", "1", "--before", "yesterday"], False, 3,
        lambda t: _refused(
            "UnknownRunError",
            "--before 'yesterday' is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)",
        ),
        id="before-not-a-cursor",
    ),
    pytest.param(_nothing, lambda t: ["runs", "--repo-dir", str(t / "missing")], False, 3,
                 lambda t: _not_a_folder(str(t / "missing"), t.resolve() / "missing"), id="repo-dir-missing"),
    pytest.param(_a_file, lambda t: ["runs", "--repo-dir", str(t / "f")], False, 3,
                 lambda t: _not_a_folder(str(t / "f"), t.resolve() / "f"), id="repo-dir-is-a-file"),
    pytest.param(_nothing, lambda t: ["runs", "--all-projects", "--pretty"], True, 0, _empty, id="pretty"),
    pytest.param(
        _newer_runs_db, lambda t: ["runs", "--all-projects"], False, 3,
        lambda t: _refused(
            "StoreSchemaError",
            f"{t / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
            " unlit is older than the database. Upgrade unlit; nothing has been changed",
        ),
        id="newer-runs-db",
    ),
])
def test_runs(client, settings, tmp_path, prepare, args, pretty, code, expected):
    prepare(tmp_path)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    document = expected(tmp_path)
    printed = json.dumps(document, indent=2, sort_keys=True) if pretty else json.dumps(document, separators=(",", ":"), sort_keys=True)
    assert (result.exit_code, result.stdout) == (code, printed + "\n")
    assert set(json.loads(result.stdout)) == ({"ok", "data"} if code == 0 else {"ok", "error"})
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)


HELP = (
    "List this project's run history, or every project's, newest first.",
    "The repository whose projection is read.",
    "List every project's runs; --repo-dir is ignored.",
    "List at most this many runs (at least 1).",
    "Start the page after this run: pass the last run id of the previous page. An ISO 8601 timestamp lists runs started"
    " strictly before it. Needs --limit.",
    "Indent the JSON envelope.",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_runs_help_is_am_s_with_unlit(client):
    own, root = _flat(client(["runs", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bruns\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)
