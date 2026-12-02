from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import BackupRefused, BackupTaken, TakeBackup

REFUSED = "unlit backup refused (target_exists): /w/copy.db; nothing has been written"


def _taken(cmd: TakeBackup) -> BackupTaken:
    return BackupTaken({"path": "/w/copy.db", "size_bytes": 8192})


def _refused(cmd: TakeBackup) -> BackupRefused:
    return BackupRefused("BackupRefusedError", REFUSED)


def _echo(cmd: TakeBackup) -> BackupTaken:
    return BackupTaken({"out": cmd.out, "is_path": isinstance(cmd.out, Path)})


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _taken, ["backup", "--out", "/w/copy.db"], 0, '{"data":{"path":"/w/copy.db","size_bytes":8192},"ok":true}\n',
        id="taken",
    ),
    pytest.param(
        _taken, ["backup", "--out", "/w/copy.db", "--pretty"], 0,
        '{\n  "data": {\n    "path": "/w/copy.db",\n    "size_bytes": 8192\n  },\n  "ok": true\n}\n',
        id="taken-pretty",
    ),
    pytest.param(
        _refused, ["backup", "--out", "/w/copy.db"], 3,
        '{"error":{"message":"' + REFUSED + '","type":"BackupRefusedError"},"ok":false}\n', id="refused",
    ),
    pytest.param(
        _refused, ["backup", "--out", "/w/copy.db", "--pretty"], 3,
        '{\n  "error": {\n    "message": "' + REFUSED + '",\n    "type": "BackupRefusedError"\n  },\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(
        _echo, ["backup", "--out", "rel/x.db"], 0, '{"data":{"is_path":true,"out":"rel/x.db"},"ok":true}\n',
        id="arguments-reach-the-controller",
    ),
    pytest.param(_echo, ["backup"], 0, '{"data":{"is_path":false,"out":null},"ok":true}\n', id="arguments-no-out"),
])
def test_backup_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(backup=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


def test_a_usage_error_never_reaches_the_controller(client):
    runstore = Mock()
    result = client(runstore=runstore)(["backup", "--nope"])
    assert (result.exit_code, runstore.backup.called, '"ok"' in result.stdout) == (2, False, False)
