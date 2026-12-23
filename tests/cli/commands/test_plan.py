import re
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from unlit.modules.planning.contract import (
    Applied,
    ApplyPlan,
    ApplyProposal,
    Checked,
    CheckProposal,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    PlannedCard,
    PlannedEdge,
    PreviewApply,
    Previewed,
    ProposalProblem,
    Refused,
    Unreadable,
)
from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked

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


REPO = Path.cwd().resolve()

PROPOSAL = Path("p.json")

PREVIEWED = Previewed(ApplyPlan(
    (PlannedCard("m", "M", "the milestone", None, ()), PlannedCard("a", "A", "a story", "m", ("b",)),
     PlannedEdge("c", "a")),
    ("b", "c"), ("z",),
))

PREVIEWED_SHOWN = (
    '{"ok": true, "data": {"would_create": [{"key": "m", "title": "M", "parent": null, "blocked_by": []}, '
    '{"key": "a", "title": "A", "parent": "m", "blocked_by": ["b"]}], "would_block": [{"key": "c", "by": "a"}], '
    '"kept": ["b", "c"], "unplanned": ["z"]}}\n'
)

NOTHING_TO_DO_SHOWN = '{"ok": true, "data": {"would_create": [], "would_block": [], "kept": ["m", "a"], "unplanned": []}}\n'

APPLIED = Applied("mid-1", ("m", "a"), (("c", "a"),), ("b", "c"), ("z",))

APPLIED_SHOWN = (
    '{"ok": true, "data": {"milestone_id": "mid-1", "created": ["m", "a"], "blocked": [{"key": "c", "by": "a"}], '
    '"kept": ["b", "c"], "unplanned": ["z"], "check": "passed"}}\n'
)

APPLIED_PRETTY = (
    '{\n  "ok": true,\n  "data": {\n    "milestone_id": "mid-1",\n    "created": [\n      "m",\n      "a"\n    ],\n'
    '    "blocked": [\n      {\n        "key": "c",\n        "by": "a"\n      }\n    ],\n    "kept": [\n      "b",\n'
    '      "c"\n    ],\n    "unplanned": [\n      "z"\n    ],\n    "check": "passed"\n  }\n}\n'
)

NOTHING_NEW_SHOWN = (
    '{"ok": true, "data": {"milestone_id": "mid-1", "created": [], "blocked": [], "kept": ["m", "a"], '
    '"unplanned": [], "check": "passed"}}\n'
)

CHECKED_SHAPE = ShapeChecked({"milestones": [{"milestone_id": "mid-1", "title": "M"}]})

SHAPE_REFUSED = (
    '{"ok": false, "error": {"type": "ShapeInvalid", "message": "story a has no subtask", "milestone_id": "mid-1", '
    '"created": ["m", "a"]}}\n'
)

PREVIEW_REFUSED = '{"ok": false, "error": {"type": "PlanBoardRefused", "message": "no board here", "created": []}}\n'

REFUSED_HALF_WAY = '{"ok": false, "error": {"type": "PlanBoardRefused", "message": "no card c-9", "created": ["m", "a"]}}\n'

NOT_VALID = Invalid((Finding("SIZE", "$.stories[0].subtasks[1]", "changes 420 lines; the limit is 300"),
                     Finding("COVERAGE", "$.spec_refs[2]", "names no requirement of the spec")), METRICS)

NOT_WELL_FORMED = Malformed((ProposalProblem("$", "is not a JSON object"),
                             ProposalProblem("$.stories[0].key", "is missing")))

NOT_READABLE = Unreadable("no such file: p.json")

APPLY = ["plan", "apply", "p.json"]

DRY_RUN = ["plan", "apply", "p.json", "--dry-run"]


@pytest.mark.parametrize("preview, apply, check, args, code, printed, asked", [
    pytest.param(PREVIEWED, None, None, DRY_RUN, 0, PREVIEWED_SHOWN,
                 (call(PreviewApply(REPO, PROPOSAL)), None, None), id="dry-run"),
    pytest.param(Previewed(ApplyPlan((), ("m", "a"), ())), None, None, DRY_RUN, 0, NOTHING_TO_DO_SHOWN,
                 (call(PreviewApply(REPO, PROPOSAL)), None, None), id="dry-run-nothing-to-do"),
    pytest.param(Refused("no board here"), None, None, DRY_RUN, 1, PREVIEW_REFUSED,
                 (call(PreviewApply(REPO, PROPOSAL)), None, None), id="dry-run-refused"),
    pytest.param(NOT_READABLE, None, None, DRY_RUN, 1, UNREADABLE,
                 (call(PreviewApply(REPO, PROPOSAL)), None, None), id="dry-run-unreadable"),
    pytest.param(None, APPLIED, CHECKED_SHAPE, APPLY, 0, APPLIED_SHOWN,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), call(CheckShape(REPO, "mid-1"))),
                 id="applied-and-checked"),
    pytest.param(None, APPLIED, CHECKED_SHAPE, [*APPLY, "--pretty"], 0, APPLIED_PRETTY,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), call(CheckShape(REPO, "mid-1"))),
                 id="applied-and-checked-pretty"),
    pytest.param(None, Applied("mid-1", (), (), ("m", "a"), ()), CHECKED_SHAPE, APPLY, 0, NOTHING_NEW_SHOWN,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), call(CheckShape(REPO, "mid-1"))),
                 id="applied-nothing-new-and-checked"),
    pytest.param(None, APPLIED, CheckRefused("ShapeInvalid", "story a has no subtask"), APPLY, 1, SHAPE_REFUSED,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), call(CheckShape(REPO, "mid-1"))),
                 id="applied-but-the-check-refused"),
    pytest.param(None, NOT_VALID, None, APPLY, 1, INVALID,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), None), id="invalid"),
    pytest.param(None, NOT_WELL_FORMED, None, APPLY, 1, MALFORMED,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), None), id="malformed"),
    pytest.param(None, NOT_READABLE, None, APPLY, 1, UNREADABLE,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), None), id="unreadable"),
    pytest.param(None, Refused("no card c-9", ("m", "a")), None, APPLY, 1, REFUSED_HALF_WAY,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), None), id="refused-half-way"),
])
def test_plan_apply_renders_the_controllers_answers(client, preview, apply, check, args, code, printed, asked):
    planning = Mock(preview=Mock(return_value=preview), apply=Mock(return_value=apply))
    runs = Mock(check=Mock(return_value=check))
    result = client(planning=planning, runs=runs)(args)
    assert (result.exit_code, result.stdout, planning.preview.call_args, planning.apply.call_args,
            runs.check.call_args) == (code, printed, *asked)


def test_a_dry_run_never_asks_for_the_apply_or_the_check(client):
    planning = Mock(preview=Mock(return_value=PREVIEWED))
    runs = Mock()
    result = client(planning=planning, runs=runs)(DRY_RUN)
    assert (result.exit_code, planning.apply.called, runs.check.called) == (0, False, False)


def test_a_refused_apply_never_asks_for_the_check(client):
    planning = Mock(apply=Mock(return_value=Refused("no card c-9", ("m",))))
    runs = Mock()
    result = client(planning=planning, runs=runs)(APPLY)
    assert (result.exit_code, runs.check.called) == (1, False)


def test_plan_apply_resolves_the_repo_dir(client, tmp_path):
    (tmp_path / "sub").mkdir()
    planning = Mock(apply=Mock(return_value=APPLIED))
    runs = Mock(check=Mock(return_value=CHECKED_SHAPE))
    result = client(planning=planning, runs=runs)([*APPLY, "--repo-dir", str(tmp_path / "sub" / "..")])
    assert (result.exit_code, planning.apply.call_args, runs.check.call_args) == (
        0, call(ApplyProposal(tmp_path.resolve(), PROPOSAL)), call(CheckShape(tmp_path.resolve(), "mid-1")),
    )


def test_plan_apply_help_names_its_arguments(client):
    shown = _plain(client()(["plan", "apply", "--help"]).output)
    texts = ("Create the cards of a milestone proposal file on the board, then check the milestone's shape.",
             "The proposal JSON file.", "The repository whose board gets the cards.",
             "List what an apply would create and block, and write nothing.", "Print indented JSON.")
    flags = ("PROPOSAL", "--repo-dir", "--dry-run", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 5, [True] * 4)
