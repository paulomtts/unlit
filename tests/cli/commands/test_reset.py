import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runs.contract import ResetRefused, ResetRun, RunReset


def _reset(cmd: ResetRun) -> RunReset:
    return RunReset({"repo_dir": cmd.repo_dir, "run_id": cmd.run_id, "status": "canceled"})


def _refused(cmd: ResetRun) -> ResetRefused:
    return ResetRefused("NotResettableError", f"run {cmd.run_id} finished (done)")


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("answer, args, code, printed, sent", [
    pytest.param(
        _reset, ["reset", "r1"], 0, '{"data":{"repo_dir":".","run_id":"r1","status":"canceled"},"ok":true}\n',
        ResetRun("r1", Path(".")), id="reset",
    ),
    pytest.param(
        _reset, ["reset", "r1", "--repo-dir", "rel/dir"], 0,
        '{"data":{"repo_dir":"rel/dir","run_id":"r1","status":"canceled"},"ok":true}\n', ResetRun("r1", Path("rel/dir")),
        id="reset-with-repo-dir",
    ),
    pytest.param(
        _reset, ["reset", "r1", "--pretty"], 0,
        '{\n  "data": {\n    "repo_dir": ".",\n    "run_id": "r1",\n    "status": "canceled"\n  },\n  "ok": true\n}\n',
        ResetRun("r1", Path(".")), id="reset-pretty",
    ),
    pytest.param(
        _refused, ["reset", "r1"], 3,
        '{"error":{"message":"run r1 finished (done)","type":"NotResettableError"},"ok":false}\n',
        ResetRun("r1", Path(".")), id="refused",
    ),
    pytest.param(
        _refused, ["reset", "r1", "--pretty"], 3,
        '{\n  "error": {\n    "message": "run r1 finished (done)",\n    "type": "NotResettableError"\n  },\n  "ok": false\n}\n',
        ResetRun("r1", Path(".")), id="refused-pretty",
    ),
])
def test_reset_renders_the_controllers_answer(client, answer, args, code, printed, sent):
    runs = Mock(reset=Mock(side_effect=answer))
    result = client(runs=runs)(args)
    assert (result.exit_code, result.stdout, runs.reset.call_args.args) == (code, printed, (sent,))


def test_reset_without_a_run_id_is_a_usage_error(client):
    runs = Mock()
    result = client(runs=runs)(["reset"])
    assert (result.exit_code, runs.reset.called) == (2, False)


def test_reset_help_names_its_argument_and_options(client):
    shown = _plain(client()(["reset", "--help"]).output)
    texts = ("Close a run nobody is driving: record it canceled under its own lease.", "A running run wants",
             "unlit cancel", "instead; a finished one needs nothing.", "The run nobody is driving to close.",
             "The repository whose projection is written.", "Indent the JSON envelope.")
    flags = ("RUN_ID", "--repo-dir", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 7, [True] * 3)
