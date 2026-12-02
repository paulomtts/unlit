import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

SEEDED = {"data": "folder", "data/unlit": "folder", "data/unlit/runs.db": "sqlite"}

HELP = (
    "Copy `runs.db` to a new file through SQLite's online-backup API: safe while runs are live, never overwriting an"
    " existing file.",
    "The file to create; default <data dir>/backups/unlit-<UTC stamp>.db.",
    "Indent the JSON envelope.",
    "--out",
    "--pretty",
)


def _data(tmp: Path) -> Path:
    return tmp / "data" / "unlit"


def _seed(tmp: Path) -> None:
    """A `runs.db` in the data folder, made with `sqlite3`: one table `kept` holding one row."""
    path = _data(tmp) / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("CREATE TABLE kept (value TEXT)")
        connection.execute("INSERT INTO kept VALUES ('before')")
        connection.commit()


def _explicit(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    return ["--out", str(tmp / "copy.db")]


def _relative_out(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    (tmp / "here").mkdir()
    monkeypatch.chdir(tmp / "here")
    return ["--out", "rel.db"]


def _default(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    return []


def _existing_target(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    (tmp / "copy.db").write_bytes(b"precious")
    return ["--out", str(tmp / "copy.db")]


def _no_target_dir(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    _seed(tmp)
    return ["--out", str(tmp / "missing" / "copy.db")]


def _no_database(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    return ["--out", str(tmp / "copy.db")]


def _pretty(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    return [*_explicit(tmp, monkeypatch), "--pretty"]


def _taken(path: Path) -> dict[str, object]:
    return {"ok": True, "data": {"path": str(path), "size_bytes": path.stat().st_size}}


def _the_default(tmp: Path) -> dict[str, object]:
    """`_taken` of the one file in the data folder's `backups` named `unlit-<YYYYMMDDTHHMMSSZ>.db`; else what is there."""
    folder = _data(tmp) / "backups"
    found = sorted(folder.iterdir())
    named = [path for path in found if re.fullmatch(re.escape(str(folder)) + r"/unlit-\d{8}T\d{6}Z\.db", str(path))]
    return _taken(named[0]) if len(named) == len(found) == 1 else {"found": [str(path) for path in found]}


def _refused(reason: str, path: Path) -> dict[str, object]:
    return {
        "ok": False,
        "error": {"type": "BackupRefusedError", "message": f"unlit backup refused ({reason}): {path}; nothing has been written"},
    }


def _printed(document: dict[str, object], pretty: bool) -> str:
    """`document` as `engine_show`/`engine_fail` print it, with its newline."""
    indent, separators = (2, None) if pretty else (None, (",", ":"))
    return json.dumps(document, indent=indent, separators=separators, sort_keys=True) + "\n"


def _left(tmp: Path) -> dict[str, object]:
    """Every path under `tmp`, relative and with a backup stamp written `<stamp>`: a folder as `"folder"`, an SQLite
    file as `"sqlite"`, any other file as its bytes."""
    return {
        re.sub(r"\d{8}T\d{6}Z", "<stamp>", str(path.relative_to(tmp))): _kind(path) for path in sorted(tmp.rglob("*"))
    }


def _kind(path: Path) -> object:
    if path.is_dir():
        return "folder"
    content = path.read_bytes()
    return "sqlite" if content.startswith(b"SQLite format 3\x00") else content


@pytest.mark.parametrize("prepare, code, expected, left, pretty", [
    pytest.param(_explicit, 0, lambda t: _taken(t / "copy.db"), {**SEEDED, "copy.db": "sqlite"}, False, id="explicit"),
    pytest.param(
        _relative_out, 0, lambda t: _taken(t / "here" / "rel.db"), {**SEEDED, "here": "folder", "here/rel.db": "sqlite"},
        False, id="relative-out",
    ),
    pytest.param(
        _default, 0, _the_default,
        {**SEEDED, "data/unlit/backups": "folder", "data/unlit/backups/unlit-<stamp>.db": "sqlite"}, False, id="default",
    ),
    pytest.param(
        _existing_target, 3, lambda t: _refused("target_exists", t / "copy.db"), {**SEEDED, "copy.db": b"precious"}, False,
        id="existing-target",
    ),
    pytest.param(
        _no_target_dir, 3, lambda t: _refused("no_target_dir", t / "missing" / "copy.db"), SEEDED, False, id="no-target-dir",
    ),
    pytest.param(_no_database, 3, lambda t: _refused("no_database", _data(t) / "runs.db"), {}, False, id="no-database"),
    pytest.param(_pretty, 0, lambda t: _taken(t / "copy.db"), {**SEEDED, "copy.db": "sqlite"}, True, id="pretty"),
])
def test_backup(client, tmp_path, monkeypatch, prepare, code, expected, left, pretty):
    args = prepare(tmp_path, monkeypatch)
    result = client(["backup", *args])
    assert (result.exit_code, result.stdout, result.stderr) == (code, _printed(expected(tmp_path), pretty), "")
    assert _left(tmp_path) == left


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_backup_help_speaks_as_unlit(client):
    own, root = _flat(client(["backup", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bbackup\b", root) is not None, re.search(r"\bam\b|am\.db|agent-manager", own + " " + root)) == (True, None)
