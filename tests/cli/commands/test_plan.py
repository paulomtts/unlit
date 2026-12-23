import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.planning.contract import (
    Checked,
    CheckProposal,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    ProposalProblem,
    Unreadable,
)

METRICS = PlanMetrics(("a1", "a2", "b1"), ("r", "s"))

METRICS_SHOWN = '{"critical_path": ["a1", "a2", "b1"], "critical_cards": 3, "lanes": ["r", "s"], "lane_count": 2}'

CHECKED = f'{{"ok": true, "data": {{"proposal": "p.json", "findings": [], "metrics": {METRICS_SHOWN}}}}}\n'

CHECKED_PRETTY = (
    '{\n  "ok": true,\n  "data": {\n    "proposal": "p.json",\n    "findings": [],\n    "metrics": {\n'
    '      "critical_path": [\n        "a1",\n        "a2",\n        "b1"\n      ],\n      "critical_cards": 3,\n'
    '      "lanes": [\n        "r",\n        "s"\n      ],\n      "lane_count": 2\n    }\n  }\n}\n'
)

INVALID = (
    '{"ok": false, "error": {"type": "ProposalInvalid", "message": "2 finding(s) in p.json", "findings": ['
    '{"rule": "SIZE", "path": "$.stories[0].subtasks[1]", "message": "changes 420 lines; the limit is 300"}, '
    '{"rule": "COVERAGE", "path": "$.spec_refs[2]", "message": "names no requirement of the spec"}], '
    f'"metrics": {METRICS_SHOWN}}}}}\n'
)

INVALID_WITHOUT_METRICS = (
    '{"ok": false, "error": {"type": "ProposalInvalid", "message": "1 finding(s) in p.json", "findings": ['
    '{"rule": "STRUCTURE", "path": "$.stories[1].after[0]", "message": "names no story"}], "metrics": null}}\n'
)

INVALID_PRETTY_EMPTY_METRICS = (
    '{\n  "ok": false,\n  "error": {\n    "type": "ProposalInvalid",\n    "message": "1 finding(s) in p.json",\n'
    '    "findings": [\n      {\n        "rule": "SIZE",\n        "path": "$.stories[0]",\n'
    '        "message": "has no subtask"\n      }\n    ],\n    "metrics": {\n      "critical_path": [],\n'
    '      "critical_cards": 0,\n      "lanes": [],\n      "lane_count": 0\n    }\n  }\n}\n'
)

MALFORMED = (
    '{"ok": false, "error": {"type": "ProposalMalformed", "message": "2 problem(s) in p.json", "problems": ['
    '{"path": "$", "message": "is not a JSON object"}, {"path": "$.stories[0].key", "message": "is missing"}]}}\n'
)

UNREADABLE = '{"ok": false, "error": {"type": "ProposalUnreadable", "message": "no such file: p.json"}}\n'


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(Checked(METRICS), ["plan", "check", "p.json"], 0, CHECKED, id="checked"),
    pytest.param(Checked(METRICS), ["plan", "check", "p.json", "--pretty"], 0, CHECKED_PRETTY, id="checked-pretty"),
    pytest.param(
        Invalid((Finding("SIZE", "$.stories[0].subtasks[1]", "changes 420 lines; the limit is 300"),
                 Finding("COVERAGE", "$.spec_refs[2]", "names no requirement of the spec")), METRICS),
        ["plan", "check", "p.json"], 1, INVALID, id="invalid",
    ),
    pytest.param(
        Invalid((Finding("STRUCTURE", "$.stories[1].after[0]", "names no story"),), None),
        ["plan", "check", "p.json"], 1, INVALID_WITHOUT_METRICS, id="invalid-without-metrics",
    ),
    pytest.param(
        Invalid((Finding("SIZE", "$.stories[0]", "has no subtask"),), PlanMetrics((), ())),
        ["plan", "check", "p.json", "--pretty"], 1, INVALID_PRETTY_EMPTY_METRICS, id="invalid-pretty-empty-metrics",
    ),
    pytest.param(
        Malformed((ProposalProblem("$", "is not a JSON object"), ProposalProblem("$.stories[0].key", "is missing"))),
        ["plan", "check", "p.json"], 1, MALFORMED, id="malformed",
    ),
    pytest.param(Unreadable("no such file: p.json"), ["plan", "check", "p.json"], 1, UNREADABLE, id="unreadable"),
])
def test_plan_check_renders_the_controllers_answer(client, answer, args, code, printed):
    planning = Mock(check=Mock(return_value=answer))
    result = client(planning=planning)(args)
    assert (result.exit_code, result.stdout, planning.check.call_args.args) == (
        code, printed, (CheckProposal(Path("p.json")),),
    )


def test_plan_check_help_names_its_argument(client):
    shown = _plain(client()(["plan", "check", "--help"]).output)
    group = _plain(client()(["plan", "--help"]).output)
    texts = ("Judge a milestone proposal file by the planning rules, and write nothing.", "The proposal JSON file.",
             "Print indented JSON.")
    flags = ("PROPOSAL", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags],
            "Check a milestone proposal file and apply it to the board." in group) == ([True] * 3, [True] * 2, True)
