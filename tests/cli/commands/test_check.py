import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked

PASSED = '{"data":{"milestones":[{"milestone_id":"m1","title":"Milestone 5"}]},"ok":true}\n'

PASSED_PRETTY = (
    '{\n  "data": {\n    "milestones": [\n      {\n        "milestone_id": "m1",\n        "title": "Milestone 5"\n'
    '      }\n    ]\n  },\n  "ok": true\n}\n'
)


def _passed(cmd: CheckShape) -> ShapeChecked:
    return ShapeChecked({"milestones": [{"milestone_id": "m1", "title": "Milestone 5"}]})


def _refused(cmd: CheckShape) -> CheckRefused:
    return CheckRefused("CardShapeError", "card shape: two\nlines")


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("answer, args, code, printed, sent", [
    pytest.param(_passed, ["check"], 0, PASSED, CheckShape(Path("."), None), id="passed"),
    pytest.param(_passed, ["check", "Milestone 5"], 0, PASSED, CheckShape(Path("."), "Milestone 5"), id="with-a-milestone"),
    pytest.param(_passed, ["check", ""], 0, PASSED, CheckShape(Path("."), ""), id="with-an-empty-name"),
    pytest.param(
        _passed, ["check", "--repo-dir", "rel/dir"], 0, PASSED, CheckShape(Path("rel/dir"), None), id="with-repo-dir",
    ),
    pytest.param(_passed, ["check", "--pretty"], 0, PASSED_PRETTY, CheckShape(Path("."), None), id="pretty"),
    pytest.param(
        _refused, ["check"], 3,
        '{"error":{"message":"card shape: two\\nlines","type":"CardShapeError"},"ok":false}\n',
        CheckShape(Path("."), None), id="refused",
    ),
    pytest.param(
        _refused, ["check", "--pretty"], 3,
        '{\n  "error": {\n    "message": "card shape: two\\nlines",\n    "type": "CardShapeError"\n  },\n  "ok": false\n}\n',
        CheckShape(Path("."), None), id="refused-pretty",
    ),
])
def test_check_renders_the_controllers_answer(client, answer, args, code, printed, sent):
    runs = Mock(check=Mock(side_effect=answer))
    result = client(runs=runs)(args)
    assert (result.exit_code, result.stdout, runs.check.call_args.args) == (code, printed, (sent,))


def test_check_with_an_unknown_option_is_a_usage_error(client):
    runs = Mock()
    result = client(runs=runs)(["check", "--card", "c1"])
    assert (result.exit_code, runs.check.called) == (2, False)


def test_check_help_names_its_argument_and_options(client):
    shown = _plain(client()(["check", "--help"]).output)
    texts = ("Check that the board has the shape a run accepts, and plan nothing.",
             "A milestone card id or title substring; every open milestone when omitted.",
             "The repository whose board is checked.", "Indent the JSON envelope.")
    flags = ("MILESTONE", "--repo-dir", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 4, [True] * 3)
