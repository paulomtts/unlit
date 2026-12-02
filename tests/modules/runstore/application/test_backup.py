"""Use case: copy the run database to a new file."""
import sqlite3
from pathlib import Path

import pytest

from tests.fakes.fake_backups import FakeBackups
from tests.fakes.fake_clock import FakeClock
from tests.modules.runstore.application.helpers import NOW, controller
from unlit.modules.runstore.contract import BackupRefused, BackupTaken, TakeBackup
from unlit.modules.runstore.domain.backup_copy import BackupCopy
from unlit.modules.runstore.domain.errors import BackupRefusedError

EXPLICIT = BackupCopy(Path("/w/rel/copy.db"), 8192)
DEFAULT = BackupCopy(Path("/d/unlit/backups/unlit-20261007T120000Z.db"), 4096)
NO_DATABASE = BackupRefusedError("no_database", Path("/d/unlit/runs.db"))
TARGET_EXISTS = BackupRefusedError("target_exists", Path("/w/copy.db"))
NO_TARGET_DIR = BackupRefusedError("no_target_dir", Path("/w/missing/copy.db"))


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param(
        {"copy": EXPLICIT}, TakeBackup(Path("rel/copy.db")),
        BackupTaken({"path": "/w/rel/copy.db", "size_bytes": 8192}), [(Path("rel/copy.db"), NOW)], id="taken-explicit",
    ),
    pytest.param(
        {"copy": DEFAULT}, TakeBackup(None),
        BackupTaken({"path": "/d/unlit/backups/unlit-20261007T120000Z.db", "size_bytes": 4096}), [(None, NOW)],
        id="taken-default",
    ),
    pytest.param(
        {"raises": NO_DATABASE}, TakeBackup(None), BackupRefused("BackupRefusedError", str(NO_DATABASE)), [(None, NOW)],
        id="refused-no-database",
    ),
    pytest.param(
        {"raises": TARGET_EXISTS}, TakeBackup(Path("/w/copy.db")), BackupRefused("BackupRefusedError", str(TARGET_EXISTS)),
        [(Path("/w/copy.db"), NOW)], id="refused-target-exists",
    ),
    pytest.param(
        {"raises": NO_TARGET_DIR}, TakeBackup(Path("/w/missing/copy.db")),
        BackupRefused("BackupRefusedError", str(NO_TARGET_DIR)), [(Path("/w/missing/copy.db"), NOW)],
        id="refused-no-target-dir",
    ),
])
def test_backup(given, when, then, calls):
    backups, clock = FakeBackups(**given), FakeClock(NOW)
    result = controller(backups=backups, clock=clock).backup(when)
    assert (result, backups.calls, clock.reads) == (then, calls, 1)


def test_an_error_the_controller_does_not_handle_propagates():
    backups = FakeBackups(raises=sqlite3.OperationalError("disk I/O error"))
    with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
        controller(backups=backups).backup(TakeBackup(None))
