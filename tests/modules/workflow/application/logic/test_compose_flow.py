import copy
from itertools import combinations

import pytest

from unlit.modules.workflow.application.logic.bundled_workflows import CHECK_PHASES, TASK
from unlit.modules.workflow.application.logic.compose_flow import compose_flow
from unlit.modules.workflow.domain.declaration import WORK_STEPS, Flow, LeftOut

PROMPT = {"path": ".unlit/prompts/security.md", "text": "Look for secrets."}
LINT = {"run": ["ruff check"]}
NO_VERIFY = "no verification: this flow has no verify step, so no suite runs on a subtask"
BUNDLED = {table["name"]: table for table in TASK["phases"]}
CHECKED = {table["name"]: table for table in CHECK_PHASES}
SUBSETS = [subset for size in range(len(WORK_STEPS) + 1) for subset in combinations(WORK_STEPS, size)]
NAMES = ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
         "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done"]


def a_flow(*, steps=None, remove=(), verify=True, tables=None):
    return Flow(None, steps, tuple(remove), verify, {} if tables is None else tables)


def composed(flow, checks=()):
    plan, problems = compose_flow(TASK["phases"], checks, flow)
    assert problems == ()
    return plan


def names_of(plan):
    return [table["name"] for table in plan.tables]


def table_of(plan, name):
    return next(table for table in plan.tables if table["name"] == name)


@pytest.mark.parametrize("checks", [pytest.param((), id="no checker"), pytest.param(CHECK_PHASES, id="a checker")])
def test_an_empty_flow_is_the_bundled_tables(checks):
    before = copy.deepcopy((TASK, CHECK_PHASES))
    at = NAMES.index("verify")
    plan = composed(a_flow(), checks)
    assert list(plan.tables) == [*TASK["phases"][:at], *checks, *TASK["phases"][at:]]
    assert (plan.left_out, plan.warnings) == ((), ())
    assert not any("_written" in table for table in plan.tables)
    table_of(plan, "explore")["inputs"].append("extra")
    table_of(plan, "worktree")["args"]["fast_forward"] = False
    assert (TASK, CHECK_PHASES) == before


@pytest.mark.parametrize("checks", [pytest.param((), id="no checker"), pytest.param(CHECK_PHASES, id="a checker")])
@pytest.mark.parametrize("remove", SUBSETS, ids=lambda subset: "remove " + (", ".join(subset) or "nothing"))
def test_every_flow_starts_with_worktree_and_ends_with_mark_done(remove, checks):
    names = names_of(composed(a_flow(remove=remove), checks))
    assert (names[0], names[-1]) == ("worktree", "mark_done")
    assert len(names) == len(set(names))


@pytest.mark.parametrize("checks, flow, names", [
    pytest.param((), a_flow(remove=["explore"]),
                 ["worktree", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done"], id="no explore"),
    pytest.param((), a_flow(remove=["validate_plan"]),
                 ["worktree", "explore", "mark_in_progress", "spec", "validate_spec", "plan", "docs_commit", "implement",
                  "review", "verify", "mark_done"], id="no validate_plan"),
    pytest.param((), a_flow(remove=["plan"]),
                 ["worktree", "explore", "mark_in_progress", "spec", "validate_spec", "docs_commit", "implement", "review",
                  "verify", "mark_done"], id="no plan"),
    pytest.param((), a_flow(remove=["spec", "plan"]),
                 ["worktree", "explore", "mark_in_progress", "implement", "review", "verify", "mark_done"],
                 id="neither spec nor plan"),
    pytest.param((), a_flow(remove=["implement"]),
                 ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "docs_commit", "review", "verify", "mark_done"], id="no implement"),
    pytest.param((), a_flow(tables={"security": {"prompt": PROMPT, "after": "validate_plan"}}),
                 ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "security", "docs_commit", "implement", "review", "verify", "mark_done"],
                 id="an own step between plan and implement"),
    pytest.param(CHECK_PHASES, a_flow(),
                 ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "docs_commit", "implement", "review", "check", "fix", "recheck", "verify", "mark_done"],
                 id="a checker"),
    pytest.param((), a_flow(verify=False),
                 ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "docs_commit", "implement", "review", "mark_done"], id="verify = false"),
    pytest.param((), a_flow(steps=("implement", "review")),
                 ["worktree", "mark_in_progress", "implement", "review", "verify", "mark_done"], id="steps = [implement, review]"),
    pytest.param((), a_flow(steps=("explore", "spec", "implement", "review")),
                 ["worktree", "explore", "mark_in_progress", "spec", "docs_commit", "implement", "review", "verify",
                  "mark_done"], id="a spec and no plan"),
    pytest.param((), a_flow(steps=("implement", "spec", "review")),
                 ["worktree", "mark_in_progress", "implement", "spec", "docs_commit", "review", "verify", "mark_done"],
                 id="a spec after implement"),
    pytest.param((), a_flow(steps=("lint",), tables={"lint": LINT}),
                 ["worktree", "mark_in_progress", "lint", "verify", "mark_done"], id="only an own step"),
])
def test_placement(checks, flow, names):
    assert names_of(composed(flow, checks)) == names


@pytest.mark.parametrize("remove, left_out", [
    pytest.param(["spec"], (LeftOut("validate_spec", "spec"),), id="no spec"),
    pytest.param(["plan"], (LeftOut("validate_plan", "plan"),), id="no plan"),
    pytest.param(["spec", "plan"], (LeftOut("validate_spec", "spec"), LeftOut("validate_plan", "plan")),
                 id="neither spec nor plan"),
    pytest.param(["plan", "validate_plan"], (), id="a validator removed with its subject is not left out"),
])
def test_a_removed_subject_takes_its_validator_with_it(remove, left_out):
    plan = composed(a_flow(remove=remove))
    assert plan.left_out == left_out
    assert set(names_of(plan)).isdisjoint({*remove, *(entry.step for entry in left_out)})


@pytest.mark.parametrize("tables, names", [
    pytest.param({"a": {"prompt": PROMPT, "after": "implement"}, "b": {"prompt": PROMPT, "after": "a"}},
                 ["implement", "a", "b", "review"], id="a second step after the first"),
    pytest.param({"a": {"prompt": PROMPT, "after": "implement"}, "b": {"prompt": PROMPT, "after": "implement"}},
                 ["implement", "a", "b", "review"], id="two steps on one anchor keep the document's order"),
    pytest.param({"a": {"prompt": PROMPT, "after": "implement"}, "b": {"prompt": PROMPT, "after": "a"},
                  "c": {"prompt": PROMPT, "after": "implement"}},
                 ["implement", "a", "c", "b", "review"], id="a later step on an anchor follows the earlier ones on it"),
    pytest.param({"a": {"prompt": PROMPT, "after": "explore"}}, ["explore", "mark_in_progress", "a", "plan_check"],
                 id="a step after explore comes after mark_in_progress"),
])
def test_after_places_a_step_and_a_second_one_after_the_first(tables, names):
    found = names_of(composed(a_flow(tables=tables)))
    at = found.index(names[0])
    assert found[at:at + len(names)] == names


def test_check_skips_to_mark_done_without_verify():
    plan = composed(a_flow(verify=False), CHECK_PHASES)
    assert table_of(plan, "check") == {**CHECKED["check"], "skip_to": "mark_done"}
    assert table_of(plan, "plan_check") == BUNDLED["plan_check"]
    assert plan.warnings == (NO_VERIFY,)
