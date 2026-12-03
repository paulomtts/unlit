import pytest

from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS, agent_reason, compose_escalated, key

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
