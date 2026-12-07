import json
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusShown

WHEN = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)


def _shown(cmd: ShowStatus) -> StatusShown:
    return StatusShown({"run_id": cmd.run_id, "repo_dir": cmd.repo_dir, "at": WHEN})


def _refused(cmd: ShowStatus) -> StatusRefused:
    return StatusRefused("UnknownRunError", f"run {cmd.run_id!r} is not in the projection for {cmd.repo_dir}")


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _shown, ["status", "run-a", "--repo-dir", "rel/dir"], 0,
        '{"data":{"at":"2026-10-07T12:00:00+00:00","repo_dir":"rel/dir","run_id":"run-a"},"ok":true}\n',
        id="shown",
    ),
    pytest.param(
        _shown, ["status"], 0, '{"data":{"at":"2026-10-07T12:00:00+00:00","repo_dir":null,"run_id":null},"ok":true}\n',
        id="shown-without-arguments",
    ),
    pytest.param(
        _shown, ["status", "--pretty"], 0,
        '{\n  "data": {\n    "at": "2026-10-07T12:00:00+00:00",\n    "repo_dir": null,\n    "run_id": null\n  },\n  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["status", "run-a", "--repo-dir", "~/x"], 3,
        '{"error":{"message":"run \'run-a\' is not in the projection for ~/x","type":"UnknownRunError"},"ok":false}\n',
        id="refused",
    ),
    pytest.param(
        _refused, ["status", "run-a", "--pretty"], 3,
        '{\n  "error": {\n    "message": "run \'run-a\' is not in the projection for None",\n    "type": "UnknownRunError"\n  },'
        '\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
])
def test_status_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(status=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


def test_status_prints_a_tree_datetime_in_iso_8601_with_a_t(client):
    tree = {"stories": [{"subtasks": [{"phases": [{"started_at": WHEN, "ended_at": WHEN}]}]}]}
    result = client(runstore=Mock(status=lambda cmd: StatusShown(tree)))(["status"])
    phase = json.loads(result.stdout)["data"]["stories"][0]["subtasks"][0]["phases"][0]
    assert (result.exit_code, phase) == (0, {"started_at": "2026-10-07T12:00:00+00:00", "ended_at": "2026-10-07T12:00:00+00:00"})


def test_the_optional_run_id_is_bracketed_once_in_the_usage(client):
    shown = " ".join(client()(["status", "--help"]).stdout.split())

    assert ("status [OPTIONS] [RUN_ID]" in shown, "[[RUN_ID]]" in shown) == (True, False)
