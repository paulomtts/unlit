"""Use case: copy the run database to a new file."""
import sqlite3
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, SANDBOX
from tests.modules.runstore.application.wired import RUNS_DB, UNLIT, RecordedRunSeed, wired
from unlit.modules.runstore.contract import BackupRefused, BackupTaken, TakeBackup
from unlit.modules.runstore.domain.errors import BackupRefusedError

EXPLICIT = SANDBOX / "rel" / "copy.db"
DEFAULT = DATA / "unlit" / "backups" / "unlit-20260101T000000Z.db"
TARGET_EXISTS = SANDBOX / "copy.db"
NO_TARGET_DIR = SANDBOX / "missing" / "copy.db"
COPY_SIZE = "the copy's size on disk"
SEEDED = (RecordedRunSeed("r1"),)


def _runs(path):
    connection = sqlite3.connect(path)
    try:
        return [row[0] for row in connection.execute("SELECT id FROM runs")]
    finally:
        connection.close()


def _sized(result):
    if isinstance(result, BackupTaken) and result.data["size_bytes"] == Path(result.data["path"]).stat().st_size:
        return BackupTaken(result.data | {"size_bytes": COPY_SIZE})
    return result


def _backup(given, when):
    runs, made, touched = given
    w = wired(runs=runs)
    for folder in made:
        folder.mkdir(parents=True)
    for path in touched:
        path.touch()
    reads = w.fakes.clock.reads
    result = w.runstore.backup(when)
    return _sized(result), w.fakes.clock.reads - reads


@pytest.mark.parametrize("given, when, then, left", [
    pytest.param(
        (SEEDED, (EXPLICIT.parent,), ()), TakeBackup(Path("rel/copy.db")),
        BackupTaken({"path": str(EXPLICIT), "size_bytes": COPY_SIZE}), lambda: _runs(EXPLICIT) == ["r1"],
        id="taken-explicit",
    ),
    pytest.param(
        (SEEDED, (), ()), TakeBackup(None),
        BackupTaken({"path": str(DEFAULT), "size_bytes": COPY_SIZE}), lambda: _runs(DEFAULT) == ["r1"],
        id="taken-default",
    ),
    pytest.param(
        ((), (), ()), TakeBackup(None),
        BackupRefused("BackupRefusedError", str(BackupRefusedError("no_database", RUNS_DB))),
        lambda: not RUNS_DB.exists(), id="refused-no-database",
    ),
    pytest.param(
        (SEEDED, (), (TARGET_EXISTS,)), TakeBackup(TARGET_EXISTS),
        BackupRefused("BackupRefusedError", str(BackupRefusedError("target_exists", TARGET_EXISTS))),
        lambda: TARGET_EXISTS.stat().st_size == 0, id="refused-target-exists",
    ),
    pytest.param(
        (SEEDED, (), ()), TakeBackup(NO_TARGET_DIR),
        BackupRefused("BackupRefusedError", str(BackupRefusedError("no_target_dir", NO_TARGET_DIR))),
        lambda: not NO_TARGET_DIR.parent.exists(), id="refused-no-target-dir",
    ),
])
def test_backup(given, when, then, left, monkeypatch):
    monkeypatch.chdir(SANDBOX)
    assert (_backup(given, when), left()) == ((then, 1), True)


def test_an_error_the_controller_does_not_handle_propagates():
    w = wired()
    UNLIT.mkdir(parents=True, exist_ok=True)
    RUNS_DB.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        w.runstore.backup(TakeBackup(SANDBOX / "copy.db"))
    assert not (SANDBOX / "copy.db").exists()
