import re
from dataclasses import dataclass

import pytest

from unlit.modules.runs.application.logic import comments
from unlit.modules.runs.application.logic.comments import (
    CAP,
    ELLIPSIS,
    agent_reason,
    compose_base_failed,
    compose_canceled,
    compose_done,
    compose_escalated,
    compose_run_end,
    key,
)

RUN = "r1"
CARD = "card-476f1040"
STORY = "story-60189137"
MILESTONE = "ms-21f4cf06"
TOKEN = "tok-1"
BRANCH = "m12/task-x-476f1040"
RELAUNCH = "unlit run --milestone ms-21f4cf06"
RUN_END_KEY = "unlit-key: r1/ms-21f4cf06/run-end:tok-1"
VERIFY = {"passed": True, "verified": [{"command": "uv run pytest", "ok": True, "tail": "5 passed"}], "detail": ""}


def a_review(*, blockers=()):
    return {
        "findings": ["a", "b"],
        "unresolved_blockers": list(blockers),
        "fix_summary": "fixed both",
        "porcelain": "",
        "commit_count": 3,
        "tagged_count": 1,
        "plan_hash": "abcd1234",
    }


def an_implement(*, blocked_reason=None):
    return {
        "blocked": blocked_reason is not None,
        "blocked_reason": blocked_reason,
        "resumed": False,
        "plan_hash": "abcd1234",
        "report": "did it",
    }


def test_cap_is_1500():
    assert CAP == 1500
    assert ELLIPSIS == "…"


def test_key_joins_run_card_and_event():
    assert key(RUN, CARD, "done") == "r1/card-476f1040/done"
    assert key(RUN, CARD, "escalated:tok-1") == "r1/card-476f1040/escalated:tok-1"


def test_agent_reason_reads_the_critic_reason_for_both_validate_phases():
    critic = {"blockers": True, "reason": "spec misses the error path", "summary": "blocked"}
    assert agent_reason({"validate_spec": critic}, "validate_spec") == "spec misses the error path"
    assert agent_reason({"validate_plan": critic}, "validate_plan") == "spec misses the error path"


def test_agent_reason_reads_blocked_reason_for_implement():
    results = {"implement": an_implement(blocked_reason="plan step 3 contradicts the spec")}
    assert agent_reason(results, "implement") == "plan step 3 contradicts the spec"


def test_agent_reason_joins_unresolved_blockers_for_review():
    results = {"review": a_review(blockers=("missing test", "wrong key"))}
    assert agent_reason(results, "review") == "missing test; wrong key"


def test_agent_reason_reads_plain_mappings_too():
    assert agent_reason({"implement": {"blocked_reason": "x"}}, "implement") == "x"
    assert agent_reason({"review": {"unresolved_blockers": ["a", "b"]}}, "review") == "a; b"


@pytest.mark.parametrize("results, phase", [
    pytest.param({"verify": {"passed": False, "detail": "red"}}, "verify", id="other-phase"),
    pytest.param({}, "implement", id="missing-entry"),
    pytest.param({"implement": an_implement(blocked_reason=None)}, "implement", id="none"),
    pytest.param({"validate_spec": {"blockers": True, "reason": "", "summary": "s"}}, "validate_spec", id="empty-string"),
    pytest.param({"validate_plan": {"blockers": True, "reason": None, "summary": "s"}}, "validate_plan", id="none-reason"),
    pytest.param({"review": a_review(blockers=())}, "review", id="empty-list"),
    pytest.param({"implement": "not a result"}, "implement", id="garbage"),
])
def test_agent_reason_is_none_without_a_failure_field(results, phase):
    assert agent_reason(results, phase) is None


def test_agent_reason_skips_empty_review_blockers():
    results = {"review": {"unresolved_blockers": ["", "missing test", ""]}}
    assert agent_reason(results, "review") == "missing test"


def escalated(*, reason, detail="review blockers: 1 unresolved", phase="review", token=TOKEN):
    return compose_escalated(run_id=RUN, card_id=CARD, token=token, failed_phase=phase, detail=detail, reason=reason)


def test_escalated_with_a_reason_golden_body():
    comment = escalated(reason="tests do not cover the empty list")
    assert comment.card_id == CARD
    assert comment.key == "r1/card-476f1040/escalated:tok-1"
    assert comment.body == "\n".join([
        "unlit · escalated · run r1",
        "phase: review",
        "detail: review blockers: 1 unresolved",
        'reason: "tests do not cover the empty list"',
        "next: `unlit resume r1`",
        "why: `unlit logs r1 card-476f1040 --phase review`",
        "unlit-key: r1/card-476f1040/escalated:tok-1",
    ])


def test_escalated_without_a_reason_has_no_quoted_text():
    comment = escalated(reason=None)
    assert comment.body == "\n".join([
        "unlit · escalated · run r1",
        "phase: review",
        "detail: review blockers: 1 unresolved",
        "next: `unlit resume r1`",
        "why: `unlit logs r1 card-476f1040 --phase review`",
        "unlit-key: r1/card-476f1040/escalated:tok-1",
    ])
    assert '"' not in comment.body


def test_escalated_without_a_detail_omits_the_detail_line():
    comment = escalated(reason=None, detail=None)
    assert "detail:" not in comment.body
    assert comment.body.split("\n")[1] == "phase: review"


def test_escalated_keys_are_lease_token_scoped():
    first = escalated(reason=None, token="tok-1")
    second = escalated(reason=None, token="tok-2")
    assert first.key == "r1/card-476f1040/escalated:tok-1"
    assert second.key == "r1/card-476f1040/escalated:tok-2"
    assert first.key != second.key
    assert second.body.split("\n")[-1] == "unlit-key: r1/card-476f1040/escalated:tok-2"


def test_a_10000_char_reason_is_cut_first_and_the_key_line_survives():
    comment = escalated(reason="x" * 10_000, detail="implement blocked", phase="implement")
    lines = comment.body.split("\n")
    assert len(comment.body) <= CAP
    assert lines[0] == "unlit · escalated · run r1"
    assert lines[1] == "phase: implement"
    assert lines[2] == "detail: implement blocked"
    assert lines[3].startswith('reason: "xxxx')
    assert lines[3].endswith('" … (truncated; see `unlit logs r1 card-476f1040 --phase implement`)')
    assert lines[3].count("x") > 1000
    assert lines[4] == "next: `unlit resume r1`"
    assert lines[5] == "why: `unlit logs r1 card-476f1040 --phase implement`"
    assert lines[-1] == "unlit-key: r1/card-476f1040/escalated:tok-1"


def test_agent_card_refs_are_broken_so_they_create_no_backlink():
    comment = escalated(reason="see [[4f31e025-aaaa]] for context")
    assert 'reason: "see [ [4f31e025-aaaa]] for context"' in comment.body
    assert "[[" not in comment.body


def test_runs_of_three_brackets_are_fully_broken():
    comment = escalated(reason="[[[x]]]")
    assert 'reason: "[ [ [x]]]"' in comment.body
    assert "[[" not in comment.body


def test_an_over_cap_reason_of_only_brackets_stays_escaped_after_the_cut():
    comment = escalated(reason="[[" * 5000)
    assert len(comment.body) <= CAP
    assert "[[" not in comment.body
    assert comment.body.split("\n")[-1] == "unlit-key: r1/card-476f1040/escalated:tok-1"


def test_an_over_cap_detail_with_no_reason_is_cut_and_keeps_the_commands():
    comment = escalated(reason=None, detail="d" * 5000, phase="implement")
    lines = comment.body.split("\n")
    assert len(comment.body) <= CAP
    assert lines[0] == "unlit · escalated · run r1"
    assert lines[-4] == "… (truncated; see `unlit logs r1 card-476f1040 --phase implement`)"
    assert lines[-3] == "next: `unlit resume r1`"
    assert lines[-2] == "why: `unlit logs r1 card-476f1040 --phase implement`"
    assert lines[-1] == "unlit-key: r1/card-476f1040/escalated:tok-1"


def test_escalated_detail_brackets_are_broken():
    comment = escalated(reason=None, detail="gate saw [[4f31e025-aaaa]]")
    assert "detail: gate saw [ [4f31e025-aaaa]]" in comment.body.split("\n")
    assert "[[" not in comment.body


def test_an_over_cap_detail_drops_the_reason_and_still_fits():
    comment = escalated(reason="short reason", detail="d" * 5000, phase="implement")
    lines = comment.body.split("\n")
    assert len(comment.body) <= CAP
    assert "short reason" not in comment.body
    assert lines[0] == "unlit · escalated · run r1"
    assert lines[1].startswith("phase: implement")
    assert lines[-4] == "… (truncated; see `unlit logs r1 card-476f1040 --phase implement`)"
    assert lines[-3] == "next: `unlit resume r1`"
    assert lines[-2] == "why: `unlit logs r1 card-476f1040 --phase implement`"
    assert lines[-1] == "unlit-key: r1/card-476f1040/escalated:tok-1"


@dataclass(frozen=True)
class AResult:
    blocked_reason: str | None = None
    plan_hash: str | None = None
    commit_count: int | None = None
    findings: tuple[str, ...] | None = None
    path: str | None = None


def done_results():
    return {
        "spec": {"path": "docs/superpowers/specs/s.md", "note": None},
        "plan": {"path": "docs/superpowers/plans/p.md", "self_reviewed": True, "note": None},
        "implement": an_implement(),
        "review": a_review(),
        "verify": VERIFY,
    }


def done(*, results=None, resumed_at=None):
    return compose_done(
        run_id=RUN, card_id=CARD, results=results if results is not None else done_results(), branch=BRANCH, resumed_at=resumed_at
    )


def test_done_fresh_golden_body():
    comment = done()
    assert comment.card_id == CARD
    assert comment.key == "r1/card-476f1040/done"
    assert comment.body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "plan: docs/superpowers/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])


def test_done_resumed_golden_body():
    comment = done(resumed_at="review")
    assert comment.key == "r1/card-476f1040/done"
    assert comment.body == "\n".join([
        "unlit · done · run r1",
        "(resumed at review)",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "plan: docs/superpowers/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])


def test_done_carries_no_agent_text():
    body = done().body
    for agent_text in ("did it", "fixed both", "5 passed", '"'):
        assert agent_text not in body


def test_done_after_a_skipped_planning_reads_the_found_plan_and_docs_commit_hash():
    results = {
        "plan_check": {"found": True, "path": ".claude/plans/p.md", "validated": True},
        "docs_commit": {"plan_hash": "feedbeef"},
        "review": a_review(),
        "verify": VERIFY,
    }
    assert done(results=results).body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: feedbeef",
        "plan: .claude/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])


def test_done_lists_only_the_verify_commands_that_passed():
    results = {
        **done_results(),
        "verify": {
            "passed": False,
            "verified": [
                {"command": "uv run pytest", "ok": True, "tail": ""},
                {"command": "uv run ruff check", "ok": False, "tail": ""},
            ],
            "detail": "",
        },
    }
    lines = done(results=results).body.split("\n")
    assert "verified: `uv run pytest`" in lines
    assert "ruff" not in "\n".join(lines)


def test_agent_reason_and_done_read_attributes_as_well_as_keys():
    results = {
        "implement": AResult(blocked_reason="plan step 3 contradicts the spec", plan_hash="abcd1234"),
        "review": AResult(commit_count=3, findings=("a", "b")),
        "spec": AResult(path="docs/superpowers/specs/s.md"),
    }
    assert agent_reason(results, "implement") == "plan step 3 contradicts the spec"
    assert done(results=results).body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "verified: nothing (this flow has no verify step)",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])


def golden_done_lines():
    return [
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "plan: docs/superpowers/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ]


@dataclass(frozen=True)
class AnAnswer:
    ok: bool
    feedback: str


def test_a_done_comment_carries_the_advice_of_its_own_steps():
    results = {
        **done_results(),
        "security_review": {"ok": True, "feedback": "rotate the key\nbefore release"},
        "changelog": {"ok": True, "feedback": "  "},
    }
    expected = golden_done_lines()
    expected.insert(-1, "advice (security_review): rotate the key before release")
    body = done(results=results).body
    assert body == "\n".join(expected)
    assert "changelog" not in body


def test_advice_cannot_open_a_board_link():
    results = {**done_results(), "step": {"ok": True, "feedback": "see [[4f31e025-aaaa]] and [[[x]]]"}}
    body = done(results=results).body
    advice = [line for line in body.split("\n") if line.startswith("advice (step): ")]
    assert len(advice) == 1
    assert "[ [4f31e025-aaaa]]" in advice[0]
    assert "[[" not in body


def test_advice_breaks_no_link_split_by_a_line_break():
    results = {**done_results(), "step": {"ok": True, "feedback": "[\n[x]]"}}
    body = done(results=results).body
    assert "advice (step): [ [x]]" in body.split("\n")
    assert "[[" not in body


@pytest.mark.parametrize(
    "value",
    [
        {"ok": True, "feedback": ""},
        {"ok": True, "feedback": "   \n "},
        {"ok": True, "feedback": "\n\r\n"},
        {"ok": True, "feedback": None},
        {"ok": True, "feedback": 7},
        {"ok": True, "feedback": "x", "extra": 1},
        {"feedback": "x"},
        AnAnswer(ok=True, feedback="x"),
        ["x"],
        "x",
        None,
    ],
    ids=["empty", "blank", "only-breaks", "none", "int", "extra-key", "no-ok", "attributes", "list", "str", "null"],
)
def test_only_an_ok_and_feedback_mapping_is_advice(value):
    results = {**done_results(), "step": value}
    assert done(results=results).body == "\n".join(golden_done_lines())


def test_advice_follows_the_order_of_the_results():
    results = {
        **done_results(),
        "b": {"ok": True, "feedback": "from b"},
        "a": {"ok": True, "feedback": "from a"},
    }
    lines = done(results=results).body.split("\n")
    findings = lines.index("review findings fixed: 2")
    b = lines.index("advice (b): from b")
    a = lines.index("advice (a): from a")
    assert findings < b < a
    assert lines[-1] == "unlit-key: r1/card-476f1040/done"


def test_an_over_cap_advice_is_cut_and_the_key_line_survives():
    results = {**done_results(), "step": {"ok": True, "feedback": "y" * 5000}}
    body = done(results=results).body
    lines = body.split("\n")
    assert len(body) <= CAP
    assert lines[0] == "unlit · done · run r1"
    assert lines[-2] == "… (truncated; see `unlit status r1`)"
    assert lines[-1] == "unlit-key: r1/card-476f1040/done"


def test_advice_of_a_failed_advisory_step_still_reaches_the_card():
    results = {**done_results(), "step": {"ok": False, "feedback": "x"}}
    assert "advice (step): x" in done(results=results).body.split("\n")


def test_a_done_comment_of_the_built_in_flow_is_unchanged():
    assert done().body == "\n".join(golden_done_lines())
    found_plan = {
        "plan_check": {"found": True, "path": ".claude/plans/p.md", "validated": True},
        "docs_commit": {"plan_hash": "feedbeef"},
        "review": a_review(),
        "verify": VERIFY,
    }
    assert done(results=found_plan).body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: feedbeef",
        "plan: .claude/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])


def test_a_done_comment_says_when_nothing_was_verified():
    results = done_results()
    del results["verify"]
    expected = golden_done_lines()
    expected[expected.index("verified: `uv run pytest`")] = "verified: nothing (this flow has no verify step)"
    assert done(results=results).body == "\n".join(expected)


def test_a_verify_that_passed_nothing_is_not_called_missing():
    results = {
        **done_results(),
        "verify": {
            "passed": False,
            "verified": [
                {"command": "uv run pytest", "ok": False, "tail": ""},
                {"command": "uv run ruff check", "ok": False, "tail": ""},
            ],
            "detail": "",
        },
    }
    lines = done(results=results).body.split("\n")
    assert not [line for line in lines if line.startswith("verified:")]


def test_the_no_verify_line_comes_before_the_advice():
    results = done_results()
    del results["verify"]
    results["step"] = {"ok": True, "feedback": "x"}
    lines = done(results=results).body.split("\n")
    assert lines[-4:] == [
        "verified: nothing (this flow has no verify step)",
        "review findings fixed: 2",
        "advice (step): x",
        "unlit-key: r1/card-476f1040/done",
    ]


def canceled(*, before_phase="implement"):
    return compose_canceled(run_id=RUN, card_id=CARD, before_phase=before_phase, branch=BRANCH, relaunch=RELAUNCH)


def base_failed(*, detail="merge conflict in src/x.py"):
    return compose_base_failed(run_id=RUN, story_id=STORY, base_branch="m12/base-story-60189137", detail=detail)


def test_canceled_golden_body():
    comment = canceled()
    assert comment.card_id == CARD
    assert comment.key == "r1/card-476f1040/cancelled"
    assert comment.body == "\n".join([
        "unlit · canceled · run r1",
        "stopped before: implement",
        "branch: m12/task-x-476f1040",
        "relaunch: `unlit run --milestone ms-21f4cf06`",
        "unlit-key: r1/card-476f1040/cancelled",
    ])


def test_cancel_comment_header_is_canceled():
    assert canceled().body.split("\n")[0] == "unlit · canceled · run r1"


def test_cancel_comment_key_keeps_legacy_spelling():
    comment = canceled(before_phase=None)
    assert comment.key == "r1/card-476f1040/cancelled"
    assert comment.body.split("\n")[-1] == "unlit-key: r1/card-476f1040/cancelled"


def test_compose_cancelled_is_gone():
    assert not hasattr(comments, "compose_cancelled")


def test_canceled_without_a_phase_omits_the_stopped_before_line():
    assert canceled(before_phase=None).body == "\n".join([
        "unlit · canceled · run r1",
        "branch: m12/task-x-476f1040",
        "relaunch: `unlit run --milestone ms-21f4cf06`",
        "unlit-key: r1/card-476f1040/cancelled",
    ])


def test_base_failed_golden_body_goes_on_the_story():
    comment = base_failed()
    assert comment.card_id == STORY
    assert comment.key == "r1/story-60189137/base-failed"
    assert comment.body == "\n".join([
        "unlit · base failed · run r1",
        "base branch: m12/base-story-60189137",
        "detail: merge conflict in src/x.py",
        "unlit-key: r1/story-60189137/base-failed",
    ])


def test_base_failed_detail_brackets_are_broken_and_an_over_cap_detail_is_cut():
    comment = base_failed(detail="[[x]] " * 1000)
    lines = comment.body.split("\n")
    assert len(comment.body) <= CAP
    assert "[[" not in comment.body
    assert lines[0] == "unlit · base failed · run r1"
    assert lines[-2] == "… (truncated; see `unlit status r1`)"
    assert lines[-1] == "unlit-key: r1/story-60189137/base-failed"


def run_end(payload, *, token=TOKEN):
    return compose_run_end(run_id=RUN, milestone_id=MILESTONE, token=token, payload=payload)


@pytest.mark.parametrize("payload, expected", [
    pytest.param(
        {
            "done": True,
            "run_id": RUN,
            "completed": ["sub-1", "sub-2", "sub-3"],
            "total": 3,
            "integrated": {"branch": "m12-integrate", "worktree": "/w", "merged": [], "resolved": []},
            "warnings": [],
        },
        ["unlit · done · run r1", "done: 3 of 3", "integrated: m12-integrate", "next: `git merge m12-integrate`"],
        id="done",
    ),
    pytest.param(
        {
            "escalated": True,
            "run_id": RUN,
            "level": 0,
            "story": "st-1",
            "subtask": "sub-1",
            "failed_phase": "review",
            "detail": "review blockers: 1 unresolved",
            "stopped": [{"story": "st-2", "subtask": "sub-2", "before_phase": "implement"}],
            "completed": ["sub-0"],
            "total": 4,
            "warnings": [],
        },
        ["unlit · escalated · run r1", "done: 1 of 4", "escalated: [[sub-1]] at review", "parked: [[sub-2]]",
         "next: `unlit resume r1`"],
        id="escalated",
    ),
    pytest.param(
        {
            "paused": True,
            "run_id": RUN,
            "stopped": [{"story": "st-2", "subtask": "sub-2", "before_phase": "implement"}],
            "completed": ["sub-0", "sub-1"],
            "pending": ["st-3"],
            "resume": "unlit resume r1",
            "total": 5,
            "warnings": [],
        },
        ["unlit · paused · run r1", "done: 2 of 5", "parked: [[sub-2]]", "next: `unlit resume r1`"],
        id="paused",
    ),
    pytest.param(
        {
            "cancelled": True,
            "run_id": RUN,
            "stopped": [
                {"story": "st-2", "subtask": "sub-2", "before_phase": "verify"},
                {"story": "st-3", "subtask": None, "before_phase": None},
            ],
            "completed": [],
            "pending": [],
            "total": 2,
            "warnings": [],
        },
        ["unlit · canceled · run r1", "done: 0 of 2", "parked: [[sub-2]], [[st-3]]",
         "next: `unlit run --milestone ms-21f4cf06`"],
        id="canceled",
    ),
])
def test_run_end_golden_bodies(payload, expected):
    comment = run_end(payload)
    assert comment.card_id == MILESTONE
    assert comment.key == "r1/ms-21f4cf06/run-end:tok-1"
    assert comment.body == "\n".join([*expected, RUN_END_KEY])


def test_run_end_reports_an_integrate_failure():
    payload = {
        "escalated": True,
        "phase": "verify",
        "story": None,
        "files": [],
        "detail": "verification failed: uv run pytest",
        "run_id": RUN,
        "completed": ["sub-1", "sub-2", "sub-3"],
        "total": 3,
        "warnings": [],
    }
    assert run_end(payload).body == "\n".join([
        "unlit · escalated · run r1",
        "done: 3 of 3",
        "integrate failed at verify: verification failed: uv run pytest",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


def test_run_end_names_the_story_an_integrate_conflict_stopped_at():
    payload = {
        "escalated": True,
        "phase": "resolve",
        "story": "st-2",
        "files": ["src/x.py"],
        "detail": "conflict in src/x.py",
        "run_id": RUN,
        "completed": [],
        "total": 2,
        "warnings": [],
    }
    assert "integrate failed at resolve on [[st-2]]: conflict in src/x.py" in run_end(payload).body.split("\n")


def test_run_end_of_a_cancel_that_escalated_names_the_escalated_card():
    payload = {
        "cancelled": True,
        "run_id": RUN,
        "stopped": [],
        "completed": ["sub-0"],
        "pending": [],
        "escalations": [{"level": 0, "story": "st-1", "subtask": "sub-1", "failed_phase": "implement", "detail": "blocked"}],
        "total": 3,
        "warnings": [],
    }
    assert run_end(payload).body == "\n".join([
        "unlit · canceled · run r1",
        "done: 1 of 3",
        "escalated: [[sub-1]] at implement",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


@pytest.mark.parametrize("cancel_key", ["cancelled", "canceled"])
@pytest.mark.parametrize("payload, expected", [
    pytest.param(
        {
            "run_id": RUN,
            "stopped": [
                {"story": "st-2", "subtask": "sub-2", "before_phase": "verify"},
                {"story": "st-3", "subtask": None, "before_phase": None},
            ],
            "completed": [],
            "pending": [],
            "total": 2,
            "warnings": [],
        },
        ["unlit · canceled · run r1", "done: 0 of 2", "parked: [[sub-2]], [[st-3]]",
         "next: `unlit run --milestone ms-21f4cf06`"],
        id="parked",
    ),
    pytest.param(
        {
            "escalated": True,
            "phase": "verify",
            "run_id": RUN,
            "stopped": [],
            "completed": ["sub-0"],
            "pending": [],
            "escalations": [{"level": 0, "story": "st-1", "subtask": "sub-1", "failed_phase": "implement", "detail": "blocked"}],
            "total": 3,
            "warnings": [],
        },
        ["unlit · canceled · run r1", "done: 1 of 3", "escalated: [[sub-1]] at implement",
         "next: `unlit run --milestone ms-21f4cf06`"],
        id="escalated",
    ),
    pytest.param(
        {"done": True, "run_id": RUN, "completed": ["sub-0"], "total": 1, "warnings": []},
        ["unlit · canceled · run r1", "done: 1 of 1", "next: `unlit run --milestone ms-21f4cf06`"],
        id="done",
    ),
])
def test_run_end_comment_reads_either_cancel_key(cancel_key, payload, expected):
    comment = run_end({cancel_key: True, **payload})
    assert comment.card_id == MILESTONE
    assert comment.key == "r1/ms-21f4cf06/run-end:tok-1"
    assert comment.body == "\n".join([*expected, RUN_END_KEY])


@pytest.mark.parametrize("false_key, true_key", [("cancelled", "canceled"), ("canceled", "cancelled")])
def test_run_end_comment_reads_a_cancel_when_the_other_key_is_false(false_key, true_key):
    payload = {false_key: False, true_key: True, "run_id": RUN, "completed": [], "total": 1}
    assert run_end(payload).body == "\n".join([
        "unlit · canceled · run r1",
        "done: 0 of 1",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


@pytest.mark.parametrize("falsy", [False, None, 0])
def test_run_end_comment_ignores_a_false_cancel_key(falsy):
    payload = {"canceled": falsy, "paused": True, "run_id": RUN, "completed": [], "total": 1}
    assert run_end(payload).body == "\n".join([
        "unlit · paused · run r1",
        "done: 0 of 1",
        "next: `unlit resume r1`",
        RUN_END_KEY,
    ])


@pytest.mark.parametrize("cancel_key", ["cancelled", "canceled"])
def test_run_end_of_a_cancel_with_an_integrated_branch_relaunches(cancel_key):
    payload = {
        cancel_key: True,
        "done": True,
        "run_id": RUN,
        "completed": ["sub-0"],
        "integrated": {"branch": "m3-integrate"},
        "total": 1,
        "warnings": [],
    }
    assert run_end(payload).body == "\n".join([
        "unlit · canceled · run r1",
        "done: 1 of 1",
        "integrated: m3-integrate",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


@pytest.mark.parametrize("cancel_key", ["cancelled", "canceled"])
@pytest.mark.parametrize("truthy", [1, "yes"])
def test_run_end_reads_a_truthy_non_bool_cancel_flag_as_canceled(cancel_key, truthy):
    payload = {cancel_key: truthy, "run_id": RUN, "completed": [], "total": 1}
    assert run_end(payload).body == "\n".join([
        "unlit · canceled · run r1",
        "done: 0 of 1",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


def test_run_end_without_a_total_reports_the_count_alone():
    body = run_end({"paused": True, "run_id": RUN, "completed": ["sub-0"]}).body
    assert body.split("\n")[1] == "done: 1"


def test_run_end_keys_are_lease_token_scoped():
    first = run_end({"done": True}, token="tok-1")
    second = run_end({"done": True}, token="tok-2")
    assert first.key == "r1/ms-21f4cf06/run-end:tok-1"
    assert second.key == "r1/ms-21f4cf06/run-end:tok-2"


def test_run_end_escapes_brackets_in_an_integrate_detail():
    payload = {"escalated": True, "phase": "verify", "story": None, "detail": "see [[x]]", "completed": []}
    body = run_end(payload).body
    assert "integrate failed at verify: see [ [x]]" in body
    assert "[[" not in body


def test_run_end_of_an_unknown_payload_does_not_raise():
    assert run_end({}).body == "\n".join(["unlit · ended · run r1", "done: 0", RUN_END_KEY])


def test_an_escalation_row_without_a_subtask_is_skipped():
    payload = {
        "escalated": True,
        "escalations": [{"subtask": None, "failed_phase": "x"}, {"subtask": "sub-2", "failed_phase": "verify"}],
        "completed": [],
    }
    assert "escalated: [[sub-2]] at verify" in run_end(payload).body.split("\n")


def test_a_payload_with_garbage_rows_still_composes():
    payload = {"escalated": True, "stopped": ["sub-2", "sub-3"], "integrated": "m12-integrate", "escalations": [], "completed": []}
    assert run_end(payload).body == "\n".join([
        "unlit · escalated · run r1",
        "done: 0",
        "next: `unlit resume r1`",
        RUN_END_KEY,
    ])


EVERY_COMPOSER = [
    pytest.param(escalated(reason="tests do not cover the empty list"), id="escalated"),
    pytest.param(done(), id="done"),
    pytest.param(canceled(), id="canceled"),
    pytest.param(base_failed(), id="base-failed"),
    pytest.param(run_end({"done": True, "completed": ["sub-1"], "total": 1, "integrated": {"branch": "m12-integrate"}}), id="run-end-done"),
    pytest.param(run_end({"escalated": True, "subtask": "sub-1", "failed_phase": "review", "completed": []}), id="run-end-escalated"),
    pytest.param(run_end({"canceled": True, "completed": []}), id="run-end-canceled"),
    pytest.param(run_end({}), id="run-end-ended"),
]


@pytest.mark.parametrize("comment", EVERY_COMPOSER)
def test_every_comment_speaks_as_unlit(comment):
    lines = comment.body.split("\n")
    assert lines[0].startswith("unlit · ")
    assert lines[-1].startswith("unlit-key: ")
    assert not any(re.search(r"\bam\b", line) for line in lines)
    assert "am-key" not in comment.body


@pytest.mark.parametrize("comment", [
    *EVERY_COMPOSER,
    pytest.param(escalated(reason="x" * 10_000, detail="implement blocked", phase="implement"), id="escalated-over-cap"),
    pytest.param(base_failed(detail="[[x]] " * 1000), id="base-failed-over-cap"),
    pytest.param(compose_escalated(run_id="r" * 2000, card_id=CARD, token=TOKEN, failed_phase="review", detail=None, reason="why"),
                 id="frame-alone-over-cap"),
    pytest.param(run_end({"paused": True, "stopped": [{"subtask": f"sub-{n}"} for n in range(300)], "completed": []}),
                 id="run-end-over-cap"),
    pytest.param(done(results={**done_results(), "verify": {"verified": [{"command": f"check-{n}", "ok": True} for n in range(300)]}}),
                 id="done-over-cap"),
    pytest.param(escalated(reason="first\nunlit-key: r1/other/done"), id="reason-forging-a-key-line"),
    pytest.param(base_failed(detail="d" * 3000 + "\nunlit-key: r1/other/done"), id="detail-forging-a-key-line-over-cap"),
])
def test_a_bodys_last_line_is_its_key(comment):
    assert comment.body.split("\n")[-1] == f"unlit-key: {comment.key}"


def test_a_canceled_story_run_ends_naming_the_story_relaunch():
    comment = compose_run_end(
        run_id=RUN, milestone_id=MILESTONE, token=TOKEN, payload={"canceled": True}, story_id="story-1",
    )

    assert "next: `unlit run --story story-1`" in comment.body.split("\n")


def test_a_run_of_a_named_flow_ends_naming_the_same_flow():
    comment = compose_run_end(
        run_id=RUN, milestone_id=MILESTONE, token=TOKEN, payload={"canceled": True}, story_id="story-1",
        branch_prefix="m9", workflow="fast",
    )

    assert "next: `unlit run --story story-1 --branch-prefix m9 --workflow fast`" in comment.body.split("\n")


NOTE_AT = "/sandbox/repo/.claude/worktrees/m12/task-x-476f1040/notes/e2.md"


def with_line(lines: list[str], index: int, line: str) -> list[str]:
    return [*lines[:index], line, *lines[index:]]


def without_a_review() -> dict:
    return {name: value for name, value in done_results().items() if name != "review"}


NO_REVIEW_LINES = [
    "unlit · done · run r1",
    "branch: m12/task-x-476f1040",
    "Plan-Hash: abcd1234",
    "spec: docs/superpowers/specs/s.md",
    "plan: docs/superpowers/plans/p.md",
    "verified: `uv run pytest`",
    "unlit-key: r1/card-476f1040/done",
]


@pytest.mark.parametrize("results, lines", [
    pytest.param({**done_results(), "note": {"path": NOTE_AT}}, with_line(golden_done_lines(), 3, f"note: {NOTE_AT}"),
                 id="with_commits"),
    pytest.param({**without_a_review(), "note": {"path": NOTE_AT}}, with_line(NO_REVIEW_LINES, 2, f"note: {NOTE_AT}"),
                 id="without_a_commits_line"),
    pytest.param({**done_results(), "note": {"path": "/wt/[[abc]]/e2.md"}},
                 with_line(golden_done_lines(), 3, "note: /wt/[ [abc]]/e2.md"), id="breaks_links"),
    pytest.param({**done_results(), "note": AResult(path=NOTE_AT)}, with_line(golden_done_lines(), 3, f"note: {NOTE_AT}"),
                 id="read_by_attribute"),
    pytest.param(done_results(), golden_done_lines(), id="no_note"),
    pytest.param({**done_results(), "note": {"path": ""}}, golden_done_lines(), id="blank_path"),
    pytest.param({**done_results(), "note": {"path": 7}}, golden_done_lines(), id="path_not_a_string"),
])
def test_a_done_comment_names_the_note_after_the_commits(results, lines):
    assert done(results=results).body == "\n".join(lines)


def test_a_board_that_could_not_be_planned():
    payload = {
        "escalated": True,
        "phase": "replan",
        "story": None,
        "files": [],
        "detail": "StoryBlockedError: story s2 is blocked by [[s1]]",
        "run_id": RUN,
        "completed": ["sub-1", "sub-2"],
        "total": 5,
        "warnings": [],
    }
    assert run_end(payload).body == "\n".join([
        "unlit · escalated · run r1",
        "done: 2 of 5",
        "the board could not be planned: StoryBlockedError: story s2 is blocked by [ [s1]]",
        "next: `unlit resume r1`",
        RUN_END_KEY,
    ])
