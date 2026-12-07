import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runs.contract import CancelRun, ControlRefused, ControlRequested


def _requested(cmd: CancelRun) -> ControlRequested:
    return ControlRequested({"command": "cancel", "repo_dir": cmd.repo_dir, "run_id": cmd.run_id})


def _refused(cmd: CancelRun) -> ControlRefused:
    return ControlRefused("NotAcceptingError", f"run {cmd.run_id} is finishing")


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("answer, args, code, printed, sent", [
    pytest.param(
        _requested, ["cancel", "r1"], 0, '{"data":{"command":"cancel","repo_dir":".","run_id":"r1"},"ok":true}\n',
        CancelRun("r1", Path(".")), id="requested",
    ),
    pytest.param(
        _requested, ["cancel", "r1", "--repo-dir", "rel/dir"], 0,
        '{"data":{"command":"cancel","repo_dir":"rel/dir","run_id":"r1"},"ok":true}\n', CancelRun("r1", Path("rel/dir")),
        id="requested-with-repo-dir",
    ),
    pytest.param(
        _requested, ["cancel", "r1", "--pretty"], 0,
        '{\n  "data": {\n    "command": "cancel",\n    "repo_dir": ".",\n    "run_id": "r1"\n  },\n  "ok": true\n}\n',
        CancelRun("r1", Path(".")), id="requested-pretty",
    ),
    pytest.param(
        _refused, ["cancel", "r1"], 3,
        '{"error":{"message":"run r1 is finishing","type":"NotAcceptingError"},"ok":false}\n',
        CancelRun("r1", Path(".")), id="refused",
    ),
    pytest.param(
        _refused, ["cancel", "r1", "--pretty"], 3,
        '{\n  "error": {\n    "message": "run r1 is finishing",\n    "type": "NotAcceptingError"\n  },\n  "ok": false\n}\n',
        CancelRun("r1", Path(".")), id="refused-pretty",
    ),
])
def test_cancel_renders_the_controllers_answer(client, answer, args, code, printed, sent):
    runs = Mock(cancel=Mock(side_effect=answer))
    result = client(runs=runs)(args)
    assert (result.exit_code, result.stdout, runs.cancel.call_args.args) == (code, printed, (sent,))


def test_cancel_without_a_run_id_is_a_usage_error(client):
    runs = Mock()
    result = client(runs=runs)(["cancel"])
    assert (result.exit_code, runs.cancel.called) == (2, False)


def test_cancel_help_names_its_argument_and_options(client):
    shown = _plain(client()(["cancel", "--help"]).output)
    texts = ("Ask a running run to stop at its next phase boundary and close it for good.", "The running run to stop.",
             "The repository whose projection is written.", "Indent the JSON envelope.")
    flags = ("RUN_ID", "--repo-dir", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 4, [True] * 3)
