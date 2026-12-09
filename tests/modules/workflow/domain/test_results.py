import json

import pytest
from pydantic import ValidationError

from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    FixResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
    StepResult,
    Verification,
)


def with_(payload, **changes):
    return {**payload, **changes}


def without(payload, key):
    return {name: value for name, value in payload.items() if name != key}


VERIFICATION = {"full_suite": ["uv run pytest"], "typecheck": "", "lint": []}
EXPLORE = {"refused": False, "reason": None, "summary": "read the result models and the gates", "verification": VERIFICATION}
CRITIC = {"blockers": False, "reason": None, "summary": "nothing blocking"}
SPEC = {"path": "docs/superpowers/specs/s.md", "note": None}
PLAN = {"path": "docs/superpowers/plans/p.md", "self_reviewed": False, "note": None}
IMPLEMENT = {"blocked": False, "blocked_reason": None, "resumed": False, "plan_hash": "a1b2c3d4", "report": "tasks 1-3 done"}
REVIEW = {
    "findings": [],
    "unresolved_blockers": [],
    "fix_summary": "nothing to fix",
    "porcelain": "",
    "commit_count": 3,
    "tagged_count": 3,
    "plan_hash": "a1b2c3d4",
}
RESOLVE = {"resolved": True, "summary": "kept both sides' edits"}
FIX = {"fixed": True, "summary": "removed the two unused imports the check named"}


@pytest.mark.parametrize("model, payload", [
    pytest.param(Verification, VERIFICATION, id="a verification is accepted"),
    pytest.param(ExploreResult, EXPLORE, id="an explore result is accepted"),
    pytest.param(CriticResult, CRITIC, id="a critic result is accepted"),
    pytest.param(SpecResult, SPEC, id="a spec result is accepted"),
    pytest.param(PlanResult, PLAN, id="a plan result is accepted"),
    pytest.param(ImplementResult, IMPLEMENT, id="an implement result is accepted"),
    pytest.param(ReviewResult, REVIEW, id="a review result is accepted"),
    pytest.param(ResolveResult, RESOLVE, id="a resolve result is accepted"),
    pytest.param(FixResult, FIX, id="a fix result is accepted"),
    pytest.param(FixResult, with_(FIX, fixed=False), id="a fix result that did not fix everything is accepted"),
    pytest.param(FixResult, with_(FIX, summary=""), id="an empty fix summary is left for the check to judge"),
    pytest.param(ExploreResult, with_(EXPLORE, summary=""), id="an empty summary is left for the gate to judge"),
    pytest.param(ExploreResult, with_(EXPLORE, refused=True, reason="refused to explore"), id="a refusal with its reason is accepted"),
    pytest.param(ImplementResult, with_(IMPLEMENT, plan_hash="nope"), id="a malformed plan hash is left for the gate to judge"),
    pytest.param(CriticResult, with_(CRITIC, blockers=True, reason="the spec contradicts the gates"),
                 id="a critic result with blockers and its reason is accepted"),
    pytest.param(PlanResult, with_(PLAN, self_reviewed=True), id="a self-reviewed plan is accepted"),
    pytest.param(ReviewResult, with_(REVIEW, findings=["the alias only applies on dump"]), id="a review with findings is accepted"),
])
def test_a_valid_payload_is_accepted_as_given(model, payload):
    assert model.model_validate(payload).model_dump() == payload


@pytest.mark.parametrize("model, payload, loc", [
    pytest.param(ExploreResult, without(EXPLORE, "summary"), ("summary",), id="an explore result without a summary is refused"),
    pytest.param(CriticResult, without(CRITIC, "reason"), ("reason",), id="a critic result without its nullable reason is refused"),
    pytest.param(SpecResult, without(SPEC, "note"), ("note",), id="a spec result without its nullable note is refused"),
    pytest.param(SpecResult, without(SPEC, "path"), ("path",), id="a spec result without a path is refused"),
    pytest.param(PlanResult, without(PLAN, "path"), ("path",), id="a plan result without a path is refused"),
    pytest.param(ImplementResult, without(IMPLEMENT, "plan_hash"), ("plan_hash",), id="an implement result without a plan hash is refused"),
    pytest.param(ReviewResult, without(REVIEW, "tagged_count"), ("tagged_count",), id="a review result without a tagged count is refused"),
    pytest.param(ResolveResult, without(RESOLVE, "resolved"), ("resolved",), id="a resolve result without resolved is refused"),
    pytest.param(ResolveResult, without(RESOLVE, "summary"), ("summary",), id="a resolve result without a summary is refused"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=without(VERIFICATION, "full_suite")), ("verification", "full_suite"),
                 id="a verification without a full suite is refused at its nested path"),
    pytest.param(ExploreResult, with_(EXPLORE, refused=1), ("refused",), id="one is not read as refused"),
    pytest.param(ExploreResult, with_(EXPLORE, summary=None), ("summary",), id="none is not a summary"),
    pytest.param(CriticResult, with_(CRITIC, blockers="true"), ("blockers",), id="the string true is not read as blockers"),
    pytest.param(SpecResult, with_(SPEC, path=["a", "b"]), ("path",), id="a list is not a spec path"),
    pytest.param(PlanResult, with_(PLAN, path=["a", "b"]), ("path",), id="a list is not a plan path"),
    pytest.param(ImplementResult, with_(IMPLEMENT, plan_hash=12345678), ("plan_hash",), id="a number is not a plan hash"),
    pytest.param(ReviewResult, with_(REVIEW, commit_count="3"), ("commit_count",), id="a numeric string is not a commit count"),
    pytest.param(ReviewResult, with_(REVIEW, commit_count=True), ("commit_count",), id="true is not the commit count one"),
    pytest.param(ReviewResult, with_(REVIEW, commit_count=3.0), ("commit_count",), id="a float is not a commit count"),
    pytest.param(ResolveResult, with_(RESOLVE, resolved="yes"), ("resolved",), id="the string yes is not read as resolved"),
    pytest.param(ResolveResult, with_(RESOLVE, resolved="true"), ("resolved",), id="the string true is not read as resolved"),
    pytest.param(ResolveResult, with_(RESOLVE, resolved=1), ("resolved",), id="one is not read as resolved"),
    pytest.param(ResolveResult, with_(RESOLVE, resolved=None), ("resolved",), id="none is not read as resolved"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=with_(VERIFICATION, full_suite="uv run pytest")),
                 ("verification", "full_suite"), id="a string is not a full suite"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=with_(VERIFICATION, full_suite=["uv run pytest", 3])),
                 ("verification", "full_suite", 1), id="a number inside the full suite is refused at its index"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=with_(VERIFICATION, lint=None)), ("verification", "lint"),
                 id="none is not a lint list"),
    pytest.param(ReviewResult, with_(REVIEW, findings=["ok", None]), ("findings", 1),
                 id="none inside the findings is refused at its index"),
    pytest.param(ExploreResult, with_(EXPLORE, skill_invoked=True), ("skill_invoked",), id="an explore result refuses an unknown key"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=with_(VERIFICATION, extra=1)), ("verification", "extra"),
                 id="a verification refuses an unknown key at its nested path"),
    pytest.param(CriticResult, with_(CRITIC, verdict="ok"), ("verdict",), id="a critic result refuses an unknown key"),
    pytest.param(SpecResult, with_(SPEC, self_reviewed=True), ("self_reviewed",), id="a spec result refuses self_reviewed"),
    pytest.param(PlanResult, with_(PLAN, skill_invoked=True), ("skill_invoked",), id="a plan result refuses skill_invoked"),
    pytest.param(ImplementResult, with_(IMPLEMENT, commits=3), ("commits",), id="an implement result refuses an unknown key"),
    pytest.param(ReviewResult, with_(REVIEW, commitCount=3), ("commitCount",), id="the camel case alias is not an input name"),
    pytest.param(ResolveResult, with_(RESOLVE, conflict_files=[]), ("conflict_files",), id="a resolve result refuses an unknown key"),
    pytest.param(FixResult, without(FIX, "fixed"), ("fixed",), id="a fix result without fixed is refused"),
    pytest.param(FixResult, without(FIX, "summary"), ("summary",), id="a fix result without a summary is refused"),
    pytest.param(FixResult, with_(FIX, fixed="yes"), ("fixed",), id="the string yes is not read as fixed"),
    pytest.param(FixResult, with_(FIX, fixed="true"), ("fixed",), id="the string true is not read as fixed"),
    pytest.param(FixResult, with_(FIX, fixed=1), ("fixed",), id="one is not read as fixed"),
    pytest.param(FixResult, with_(FIX, fixed=None), ("fixed",), id="none is not read as fixed"),
    pytest.param(FixResult, with_(FIX, findings=[]), ("findings",), id="a fix result refuses an unknown key"),
])
def test_a_bad_payload_is_refused_at_the_field(model, payload, loc):
    with pytest.raises(ValidationError) as caught:
        model.model_validate(payload)
    assert [error["loc"] for error in caught.value.errors()] == [loc]


def test_a_result_file_read_as_json_text_is_held_to_the_same_rules():
    assert ReviewResult.model_validate_json(json.dumps(REVIEW)).model_dump() == REVIEW
    with pytest.raises(ValidationError) as caught:
        ReviewResult.model_validate_json(json.dumps(with_(REVIEW, commit_count="3")))
    assert [error["loc"] for error in caught.value.errors()] == [("commit_count",)]


def test_a_fix_result_read_as_json_text_is_held_to_the_same_rules():
    assert FixResult.model_validate_json(json.dumps(FIX)).model_dump() == FIX
    with pytest.raises(ValidationError) as caught:
        FixResult.model_validate_json(json.dumps(with_(FIX, fixed="true")))
    assert [error["loc"] for error in caught.value.errors()] == [("fixed",)]


@pytest.mark.parametrize("model, key", [
    pytest.param(SpecResult, "self_reviewed", id="a spec result has no self_reviewed field"),
    pytest.param(PlanResult, "skill_invoked", id="a plan result has no skill_invoked field"),
])
def test_a_model_has_no_field_for_a_retired_key(model, key):
    assert key not in model.model_fields


def test_a_plain_dump_names_every_field_in_snake_case():
    review = ReviewResult.model_validate(REVIEW).model_dump()
    explore = ExploreResult.model_validate(EXPLORE).model_dump()
    assert (review["commit_count"], review["tagged_count"]) == (3, 3)
    assert "commitCount" not in review and "taggedCount" not in review
    assert explore["verification"]["full_suite"] == ["uv run pytest"]
    assert "fullSuite" not in explore["verification"]


def test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case():
    assert ReviewResult.model_validate(REVIEW).model_dump(by_alias=True) == {
        "findings": [],
        "unresolved_blockers": [],
        "fix_summary": "nothing to fix",
        "porcelain": "",
        "commitCount": 3,
        "taggedCount": 3,
        "plan_hash": "a1b2c3d4",
    }


def test_an_explore_result_dumped_by_alias_names_full_suite_in_camel_case():
    dumped = ExploreResult.model_validate(EXPLORE).model_dump(by_alias=True)
    assert dumped["verification"] == {"fullSuite": ["uv run pytest"], "typecheck": "", "lint": []}


def test_a_spec_result_dumps_snake_case_and_round_trips():
    spec = SpecResult(path="docs/superpowers/specs/s.md", note="narrowed the card to three edits")
    dumped = spec.model_dump(mode="json")
    assert dumped == {"path": "docs/superpowers/specs/s.md", "note": "narrowed the card to three edits"}
    assert SpecResult(**dumped) == spec


@pytest.mark.parametrize("model, fields", [
    pytest.param(Verification, {"full_suite", "typecheck", "lint"}, id="verification"),
    pytest.param(ExploreResult, {"refused", "reason", "summary", "verification"}, id="explore"),
    pytest.param(CriticResult, {"blockers", "reason", "summary"}, id="critic"),
    pytest.param(SpecResult, {"path", "note"}, id="spec"),
    pytest.param(PlanResult, {"path", "self_reviewed", "note"}, id="plan"),
    pytest.param(ImplementResult, {"blocked", "blocked_reason", "resumed", "plan_hash", "report"}, id="implement"),
    pytest.param(ReviewResult, {"findings", "unresolved_blockers", "fix_summary", "porcelain", "commit_count", "tagged_count", "plan_hash"},
                 id="review with its counts in snake case"),
    pytest.param(ResolveResult, {"resolved", "summary"}, id="resolve"),
    pytest.param(FixResult, {"fixed", "summary"}, id="fix"),
])
def test_the_schema_requires_every_field_and_forbids_extras(model, fields):
    schema = model.model_json_schema()
    assert set(schema["required"]) == fields
    assert set(schema["properties"]) == fields
    assert schema["additionalProperties"] is False


def test_the_explore_schema_holds_verification_under_its_defs():
    schema = ExploreResult.model_json_schema()
    assert set(schema["$defs"]["Verification"]["required"]) == {"full_suite", "typecheck", "lint"}


def test_the_verification_schema_keeps_its_two_descriptions():
    properties = Verification.model_json_schema()["properties"]
    assert properties["typecheck"]["description"] == (
        "The repo's typecheck command, exactly as you would type it, or an empty string when it has none. "
        "Never prose such as 'none' or 'n/a'."
    )
    assert properties["lint"]["description"] == (
        "The repo's lint commands, each exactly as you would type it, or an empty list when it has none."
    )


OK_DESCRIPTION = "false when something must change before this card can go on; true otherwise"
FEEDBACK_DESCRIPTION = "what must change, written for whoever will change it; with ok true, advice or an empty string"


def test_step_result_describes_both_fields():
    schema = StepResult.model_json_schema()
    assert (schema["properties"]["ok"]["description"], schema["properties"]["feedback"]["description"]) == (
        OK_DESCRIPTION, FEEDBACK_DESCRIPTION)
    assert (set(schema["required"]), set(schema["properties"]), schema["additionalProperties"]) == (
        {"ok", "feedback"}, {"ok", "feedback"}, False)


def test_step_result_holds_an_answer():
    assert StepResult.model_validate({"ok": False, "feedback": "add a test"}) == StepResult(ok=False, feedback="add a test")
    assert StepResult.model_validate_json('{"ok": true, "feedback": ""}') == StepResult(ok=True, feedback="")


@pytest.mark.parametrize("payload", [
    pytest.param({"ok": True, "feedback": "", "extra": 1}, id="an unknown key"),
    pytest.param({"ok": "true", "feedback": ""}, id="ok as a string"),
    pytest.param({"ok": 1, "feedback": ""}, id="ok as an integer"),
    pytest.param({"ok": False}, id="feedback missing"),
    pytest.param({"feedback": "x"}, id="ok missing"),
])
def test_step_result_refuses_what_it_does_not_hold(payload):
    with pytest.raises(ValidationError):
        StepResult.model_validate(payload)
