import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

UNKNOWN = "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"
ESCAPE = "run '../escape' is not in the projection (`unlit runs --all-projects` lists the ones that are)"
EXACTLY_ONE = (
    "give exactly one of RUN_ID, --all (or --all-projects) or --project:"
    " `unlit watch RUN_ID` reads one run, `unlit watch --all` every run of every"
    " project, `unlit watch --project PATH` one repository's runs"
)
NEEDS_FOLLOW = (
    "--from-now needs --follow: it skips the backlog of a stream,"
    " and without --follow there is only the backlog"
)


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
    return {"ok": True, "data": {"events": []}}


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _newer(tmp: Path) -> dict[str, object]:
    return _refused(
        "StoreSchemaError",
        f"{tmp / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
        " unlit is older than the database. Upgrade unlit; nothing has been changed",
    )


def _printed(document: dict[str, object], pretty: bool) -> str:
    """`document` as `engine_show`/`engine_fail` print it, with its newline."""
    indent, separators = (2, None) if pretty else (None, (",", ":"))
    return json.dumps(document, indent=indent, separators=separators, sort_keys=True) + "\n"


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, args, code, expected, pretty", [
    pytest.param(_nothing, lambda t: ["watch", "--all"], 0, _empty, False, id="all-empty"),
    pytest.param(_nothing, lambda t: ["watch", "--all-projects"], 0, _empty, False, id="all-projects-empty"),
    pytest.param(_repo, lambda t: ["watch", "--project", str(t / "repo")], 0, _empty, False, id="project-empty"),
    pytest.param(_nothing, lambda t: ["watch", "--project", str(t / "missing")], 0, _empty, False, id="project-missing"),
    pytest.param(
        _nothing, lambda t: ["watch", "run-x"], 3, lambda t: _refused("UnknownRunError", UNKNOWN), False, id="unknown-run",
    ),
    pytest.param(
        _nothing, lambda t: ["watch", "run-x", "--follow"], 3, lambda t: _refused("UnknownRunError", UNKNOWN), False,
        id="unknown-run-follow",
    ),
    pytest.param(
        _nothing, lambda t: ["watch", "../escape"], 3, lambda t: _refused("UnknownRunError", ESCAPE), False, id="path-like-run",
    ),
    pytest.param(_nothing, lambda t: ["watch"], 3, lambda t: _refused("CliError", EXACTLY_ONE), False, id="exactly-one"),
    pytest.param(
        _nothing, lambda t: ["watch", "--all", "--from-now"], 3, lambda t: _refused("CliError", NEEDS_FOLLOW), False,
        id="from-now-without-follow",
    ),
    pytest.param(
        _nothing, lambda t: ["watch", "--all", "--follow", "--since", "-1"], 3,
        lambda t: _refused("CliError", "--since must be 0 or more, got -1"), False, id="since-negative-follow",
    ),
    pytest.param(_nothing, lambda t: ["watch", "--all", "--pretty"], 0, _empty, True, id="pretty"),
    pytest.param(_newer_runs_db, lambda t: ["watch", "--all"], 3, _newer, False, id="newer-runs-db"),
    pytest.param(_newer_runs_db, lambda t: ["watch", "--all", "--follow"], 3, _newer, False, id="newer-runs-db-follow"),
])
def test_watch(client, settings, tmp_path, prepare, args, code, expected, pretty):
    prepare(tmp_path)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    assert (result.exit_code, result.stdout, result.stderr) == (code, _printed(expected(tmp_path), pretty), "")
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)
    assert (settings.data_dir / "runs").exists() is False


@pytest.mark.parametrize("args", [
    pytest.param(["watch", "--all", "--since", "abc"], id="since-not-an-integer"),
    pytest.param(["watch", "--all", "--since-seq", "abc"], id="since-seq-not-an-integer"),
])
def test_watch_usage_errors(client, settings, args):
    before = _snapshot(settings.data_dir)
    result = client(args)
    assert (result.exit_code, '"ok"' in result.stdout, _snapshot(settings.data_dir)) == (2, False, before)


HELP = (
    "Print a run's events, every run's, or one repository's, once as one envelope, in gseq order.",
    "Each event is a journal line plus its gseq.",
    "With --follow, print a hello line and then each event as its own line of JSON,",
    "A refusal is still one envelope at exit 3, printed before any stream line.",
    "The run whose events are read. Omit it and pass --all, --all-projects or --project.",
    "Read every run's events, of every project.",
    "Read every run's events, of every project (the same as --all).",
    "Read only the runs of this repository. A path that never ran has no events.",
    "Only events whose per-run seq is greater than SEQ (default 0); across runs, each run's own seq.",
    "Keep printing events, one JSON object per line, until interrupted.",
    "Only events whose global gseq is greater than GSEQ: resume after the last gseq you read. Exclusive with --from-now.",
    "With --follow, skip the backlog: print only events appended after the command starts. Exclusive with --since and --since-seq.",
    "Indent the JSON envelope.",
    "[RUN_ID]",
    "PATH",
    "SEQ",
    "GSEQ",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_watch_help_is_am_s(client):
    own, root = _flat(client(["watch", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bwatch\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)
