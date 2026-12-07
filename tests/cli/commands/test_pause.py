import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runs.contract import ControlRefused, ControlRequested, PauseRun


def _requested(cmd: PauseRun) -> ControlRequested:
    return ControlRequested({"command": "pause", "repo_dir": cmd.repo_dir, "run_id": cmd.run_id})


def _refused(cmd: PauseRun) -> ControlRefused:
    return ControlRefused("NotRunningError", f"run {cmd.run_id} is stopped")


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("answer, args, code, printed, sent", [
    pytest.param(
        _requested, ["pause", "r1"], 0, '{"data":{"command":"pause","repo_dir":".","run_id":"r1"},"ok":true}\n',
        PauseRun("r1", Path(".")), id="requested",
    ),
    pytest.param(
        _requested, ["pause", "r1", "--repo-dir", "rel/dir"], 0,
        '{"data":{"command":"pause","repo_dir":"rel/dir","run_id":"r1"},"ok":true}\n', PauseRun("r1", Path("rel/dir")),
        id="requested-with-repo-dir",
    ),
    pytest.param(
        _requested, ["pause", "r1", "--pretty"], 0,
        '{\n  "data": {\n    "command": "pause",\n    "repo_dir": ".",\n    "run_id": "r1"\n  },\n  "ok": true\n}\n',
        PauseRun("r1", Path(".")), id="requested-pretty",
    ),
    pytest.param(
        _refused, ["pause", "r1"], 3, '{"error":{"message":"run r1 is stopped","type":"NotRunningError"},"ok":false}\n',
        PauseRun("r1", Path(".")), id="refused",
    ),
    pytest.param(
        _refused, ["pause", "r1", "--pretty"], 3,
        '{\n  "error": {\n    "message": "run r1 is stopped",\n    "type": "NotRunningError"\n  },\n  "ok": false\n}\n',
        PauseRun("r1", Path(".")), id="refused-pretty",
    ),
])
def test_pause_renders_the_controllers_answer(client, answer, args, code, printed, sent):
    runs = Mock(pause=Mock(side_effect=answer))
    result = client(runs=runs)(args)
    assert (result.exit_code, result.stdout, runs.pause.call_args.args) == (code, printed, (sent,))


def test_pause_without_a_run_id_is_a_usage_error(client):
    runs = Mock()
    result = client(runs=runs)(["pause"])
    assert (result.exit_code, runs.pause.called) == (2, False)


def test_pause_help_names_its_argument_and_options(client):
    shown = _plain(client()(["pause", "--help"]).output)
    texts = ("Ask a running run to park at its next phase boundary", "unlit resume", "The running run to park.",
             "The repository whose projection is written.", "Indent the JSON envelope.")
    flags = ("RUN_ID", "--repo-dir", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 5, [True] * 3)
