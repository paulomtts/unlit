import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

UNKNOWN = "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"

EMPTY_UNKNOWN = "run '' is not in the projection (`unlit runs --all-projects` lists the ones that are)"


def _nothing(tmp: Path) -> None:
    return None


def _repo(tmp: Path) -> None:
    (tmp / "repo").mkdir()


def _newer_runs_db(tmp: Path) -> None:
    path = tmp / "data" / "unlit" / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA user_version = 1000")


def _empty(tmp: Path) -> dict[str, object]:
    return {"ok": True, "data": {"events": [], "head": 0}}


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, cwd, args, pretty, code, expected", [
    pytest.param(_nothing, None, lambda t: ["events", "run-x"], False, 3, lambda t: _refused("UnknownRunError", UNKNOWN),
                 id="unknown-run-no-database"),
    pytest.param(_nothing, None, lambda t: ["events", "run-x", "--tail", "2"], False, 3,
                 lambda t: _refused("UnknownRunError", UNKNOWN), id="unknown-run-tail-no-database"),
    pytest.param(_nothing, None, lambda t: ["events", ""], False, 3, lambda t: _refused("UnknownRunError", EMPTY_UNKNOWN),
                 id="empty-run-id"),
    pytest.param(_nothing, None, lambda t: ["events", "--escalations"], False, 0, _empty, id="escalations-no-database"),
    pytest.param(_repo, None, lambda t: ["events", "--escalations", "--project", str(t / "repo")], False, 0, _empty,
                 id="escalations-project-no-database"),
    pytest.param(_nothing, None, lambda t: ["events", "--escalations", "--project", str(t / "missing")], False, 0, _empty,
                 id="escalations-missing-project"),
    pytest.param(_nothing, None, lambda t: ["events"], False, 3,
                 lambda t: _refused("CliError", "RUN is required unless --escalations is given"), id="cli-error-form"),
    pytest.param(_nothing, None, lambda t: ["events", "run-x", "--limit", "0"], False, 3,
                 lambda t: _refused("CliError", "--limit must be at least 1, got 0"), id="cli-error-value"),
    pytest.param(_nothing, None, lambda t: ["events", "run-x", "--tail", "5", "--after-seq", "0"], False, 3,
                 lambda t: _refused("CliError", "--tail cannot be combined with --after-seq"), id="cli-error-combination"),
    pytest.param(_nothing, "elsewhere", lambda t: ["events", "--escalations", "--after-seq", "0"], False, 0, _empty,
                 id="ignores-the-working-folder"),
    pytest.param(_nothing, None, lambda t: ["events", "--escalations", "--pretty"], True, 0, _empty, id="pretty"),
    pytest.param(
        _newer_runs_db, None, lambda t: ["events", "--escalations"], False, 3,
        lambda t: _refused(
            "StoreSchemaError",
            f"{t / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
            " unlit is older than the database. Upgrade unlit; nothing has been changed",
        ),
        id="newer-runs-db",
    ),
])
def test_events(client, settings, tmp_path, monkeypatch, prepare, cwd, args, pretty, code, expected):
    prepare(tmp_path)
    if cwd is not None:
        (tmp_path / cwd).mkdir()
        monkeypatch.chdir(tmp_path / cwd)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    document = expected(tmp_path)
    printed = json.dumps(document, indent=2, sort_keys=True) if pretty else json.dumps(document, separators=(",", ":"), sort_keys=True)
    assert (result.exit_code, result.stdout) == (code, printed + "\n")
    assert set(json.loads(result.stdout)) == ({"ok", "data"} if code == 0 else {"ok", "error"})
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)


@pytest.mark.parametrize("args", [
    pytest.param(["events", "run-x", "--repo-dir", "."], id="repo-dir-is-no-option"),
    pytest.param(["events", "run-x", "--limit", "x"], id="limit-not-an-integer"),
])
def test_events_usage_errors(client, settings, args):
    before = _snapshot(settings.data_dir)
    result = client(args)
    assert (result.exit_code, _snapshot(settings.data_dir)) == (2, before)


HELP = (
    "List one run's events, or every run's escalations, in gseq order, with the machine-wide head.",
    "The run is found by id alone, whichever repository recorded it.",
    "--before-seq (with --limit) to read the previous one; --tail N reads the last N.",
    "The run whose events are read.",
    "instead of one run's. Not with RUN, --tail or --before-seq.",
    "A path that never ran is an empty page.",
    "List events with a gseq above this (0 or more). To page forward, pass the last gseq of the previous page.",
    "List at most this many events (at least 1).",
    "List the run's last N events (at least 1). Not with --after-seq, --before-seq or --limit.",
    "To page backwards, pass the first gseq of the previous page. Not with --after-seq or --tail.",
    "Indent the JSON envelope.",
    "RUN",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_events_help_is_am_s(client):
    own, root = _flat(client(["events", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bevents\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)
