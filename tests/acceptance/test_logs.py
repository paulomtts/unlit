import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

SINCE_NEEDS_FOLLOW = "--since-offset needs --follow: it resumes a stream, and without --follow there is no stream"


def _nothing(tmp: Path) -> None:
    return None


def _repo(tmp: Path) -> None:
    (tmp / "repo").mkdir()


def _a_file(tmp: Path) -> None:
    (tmp / "f").write_text("x", encoding="utf-8")


def _newer_runs_db(tmp: Path) -> None:
    _repo(tmp)
    path = tmp / "data" / "unlit" / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA user_version = 1000")


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _scoped(tmp: Path) -> dict[str, object]:
    folder = tmp.resolve() / "repo"
    return _refused("UnknownRunError", f"run 'run-x' is not in the projection for {folder} (`unlit runs` lists the ones that are)")


def _repo_args(tmp: Path, *extra: str) -> list[str]:
    return ["logs", "run-x", "card-1", *extra, "--repo-dir", str(tmp / "repo")]


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, args, pretty, expected", [
    pytest.param(_repo, lambda t: _repo_args(t), False, _scoped, id="unknown-run"),
    pytest.param(_repo, lambda t: _repo_args(t, "--phase", "implement", "--attempt", "1"), False, _scoped, id="unknown-run-phase"),
    pytest.param(_repo, lambda t: _repo_args(t, "--follow"), False, _scoped, id="unknown-run-follow"),
    pytest.param(
        _a_file, lambda t: ["logs", "run-x", "card-1", "--repo-dir", str(t / "f")], False,
        lambda t: _refused("RepoDirError", f"--repo-dir {str(t / 'f')!r} is not a directory (resolved to {t.resolve() / 'f'})"),
        id="repo-dir-not-a-folder",
    ),
    pytest.param(
        _nothing, lambda t: ["logs", "run-x", "card-1", "--since-offset", "0"], False,
        lambda t: _refused("CliError", SINCE_NEEDS_FOLLOW), id="since-offset-without-follow",
    ),
    pytest.param(
        _nothing, lambda t: ["logs", "run-x", "card-1", "--follow", "--since-offset", "-1"], False,
        lambda t: _refused("CliError", "--since-offset must be 0 or more, got -1"), id="since-offset-negative",
    ),
    pytest.param(_repo, lambda t: _repo_args(t, "--pretty"), True, _scoped, id="pretty"),
    pytest.param(
        _newer_runs_db, lambda t: _repo_args(t), False,
        lambda t: _refused(
            "StoreSchemaError",
            f"{t / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
            " unlit is older than the database. Upgrade unlit; nothing has been changed",
        ),
        id="newer-runs-db",
    ),
])
def test_logs(client, settings, tmp_path, prepare, args, pretty, expected):
    prepare(tmp_path)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    document = expected(tmp_path)
    printed = json.dumps(document, indent=2, sort_keys=True) if pretty else json.dumps(document, separators=(",", ":"), sort_keys=True)
    assert (result.exit_code, result.stdout) == (3, printed + "\n")
    assert set(json.loads(result.stdout)) == {"ok", "error"}
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)
    assert (settings.data_dir / "runs").exists() is False


@pytest.mark.parametrize("args", [
    pytest.param(["logs", "run-x"], id="missing-card"),
    pytest.param(["logs", "run-x", "card-1", "--attempt", "x"], id="attempt-not-an-integer"),
    pytest.param(["logs", "run-x", "card-1", "--since-offset", "x"], id="since-offset-not-an-integer"),
    pytest.param(["logs", "run-x", "card-1", "--nope"], id="unknown-option"),
])
def test_logs_usage_errors(client, settings, args):
    before = _snapshot(settings.data_dir)
    result = client(args)
    assert (result.exit_code, _snapshot(settings.data_dir)) == (2, before)


HELP = (
    "Print one attempt's prompt, result and captured stdout/stderr.",
    "With --follow, print a hello line naming the attempt's stdout file and then its bytes as",
    "A refusal is still one envelope at exit 3, printed before any stream line.",
    "The run to read.",
    "The subtask card id.",
    "Which phase. Defaults to the last one with attempts.",
    "Which attempt. Defaults to the highest recorded.",
    "Keep printing the attempt's stdout as it grows, one JSON object per line;",
    "With --follow, start at this byte offset of the stdout file (default 0).",
    "The repository whose projection is read.",
    "Indent the JSON envelope.",
    "RUN_ID",
    "CARD",
    "BYTES",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_logs_help_is_am_s(client):
    own, root = _flat(client(["logs", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\blogs\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)
