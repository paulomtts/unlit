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


SECURITY = {"prompt": PROMPT, "after": "implement"}
EVERY_INPUT = ["card", "parent_story", "branch", "base_branch", "spec_path", "plan_path", "feedback"]
AGENT = {"name": "security", "role": "security", "prompt": PROMPT, "result": "step", "blocks": True, "timeout_minutes": 30,
         "retry": {"max_attempts": 2, "on": ["schema_invalid"]}}


@pytest.mark.parametrize("flow, table", [
    pytest.param(a_flow(tables={"security": SECURITY}),
                 {**AGENT, "inputs": [*EVERY_INPUT, "plan_hash"], "gates": ["step_ok"], "notes": ["one_shot", "trailer"]},
                 id="blocking, after spec and plan"),
    pytest.param(a_flow(remove=["spec", "validate_spec", "plan", "validate_plan"], tables={"security": SECURITY}),
                 {**AGENT, "inputs": ["card", "parent_story", "branch", "base_branch", "feedback"], "gates": ["step_ok"],
                  "notes": ["one_shot"]},
                 id="blocking, with no spec and no plan"),
    pytest.param(a_flow(steps=("explore", "plan", "security", "implement", "spec"), tables={"security": {"prompt": PROMPT}}),
                 {**AGENT, "inputs": ["card", "parent_story", "branch", "base_branch", "plan_path", "feedback"],
                  "gates": ["step_ok"], "notes": ["one_shot", "no_commit"]}, id="blocking, after plan and before spec"),
    pytest.param(a_flow(tables={"security": {**SECURITY, "blocks": False}}),
                 {**AGENT, "blocks": False, "inputs": [*EVERY_INPUT, "plan_hash"], "notes": ["one_shot", "trailer"]},
                 id="advisory"),
    pytest.param(a_flow(tables={"security": {**SECURITY, "model": "claude-opus-5-5", "inputs": ["branch", "base_branch"],
                                             "on_fail": "implement", "max_loops": 2, "timeout_minutes": 45}}),
                 {**AGENT, "model": "claude-opus-5-5", "inputs": ["branch", "base_branch", "plan_hash"], "gates": ["step_ok"],
                  "on_fail": {"phase": "implement", "max_loops": 2}, "timeout_minutes": 45, "limit_minutes": 45,
                  "notes": ["one_shot", "trailer"]},
                 id="every optional key written"),
])
def test_an_own_agent_step_becomes_a_phase_table(flow, table):
    assert table_of(composed(flow), "security") == table


BUILD = {"name": "build", "step": "run_commands", "args": {"step_commands": ["cargo build --locked"]}}


@pytest.mark.parametrize("written, table", [
    pytest.param({"run": ["cargo build --locked"], "after": "implement", "on_fail": "implement"},
                 {**BUILD, "gates": ["step_ok"], "on_fail": {"phase": "implement"}}, id="blocking, with on_fail"),
    pytest.param({"run": ["cargo build --locked"], "after": "implement", "on_fail": "implement", "max_loops": 3},
                 {**BUILD, "gates": ["step_ok"], "on_fail": {"phase": "implement", "max_loops": 3}},
                 id="blocking, with on_fail and max_loops"),
    pytest.param({"run": ["cargo build --locked"], "after": "implement"}, {**BUILD, "gates": ["step_ok"]}, id="blocking"),
    pytest.param({"run": ["cargo build --locked"], "after": "review", "blocks": False}, {**BUILD, "best_effort": True},
                 id="advisory"),
])
def test_a_command_step_becomes_a_step_table(written, table):
    assert table_of(composed(a_flow(tables={"build": written})), "build") == table


@pytest.mark.parametrize("checks, name, written, table, others", [
    pytest.param((), "implement", {"model": "claude-opus-5-5", "timeout_minutes": 120},
                 {**BUNDLED["implement"], "model": "claude-opus-5-5", "timeout_minutes": 120, "limit_minutes": 120}, {},
                 id="implement with model and timeout_minutes"),
    pytest.param((), "validate_plan", {"max_loops": 3},
                 {**BUNDLED["validate_plan"], "on_fail": {"phase": "plan", "max_loops": 3}}, {},
                 id="max_loops alone on validate_plan"),
    pytest.param((), "review", {"instructions": "Reject any new dependency.", "inputs": ["branch", "base_branch"],
                                "on_fail": "implement", "max_loops": 2},
                 {**BUNDLED["review"], "instructions": "Reject any new dependency.", "inputs": ["branch", "base_branch"],
                  "on_fail": {"phase": "implement", "max_loops": 2}},
                 {"implement": {**BUNDLED["implement"], "inputs": [*BUNDLED["implement"]["inputs"], "feedback"]}},
                 id="review with instructions, inputs and on_fail"),
    pytest.param((), "spec", {"prompt": PROMPT},
                 {**BUNDLED["spec"], "prompt": PROMPT, "notes": ["one_shot", "no_commit", "writes_spec", "answer_spec"]}, {},
                 id="spec with its own prompt"),
    pytest.param(CHECK_PHASES, "fix", {"instructions": "Keep each fix to one file."},
                 {**CHECKED["fix"], "instructions": "Keep each fix to one file."}, {},
                 id="fix with instructions and a checker"),
    pytest.param(CHECK_PHASES, "fix", {"on_fail": "review"},
                 {**CHECKED["fix"], "on_fail": {"phase": "review"}},
                 {"review": {**BUNDLED["review"], "inputs": [*BUNDLED["review"]["inputs"], "feedback"]}},
                 id="fix may send a failure to any work step"),
])
def test_a_built_in_table_is_laid_over_its_bundled_one(checks, name, written, table, others):
    plan = composed(a_flow(tables={name: written}), checks)
    assert table_of(plan, name) == table
    empty = composed(a_flow(), checks)
    assert [other for other in plan.tables if other["name"] != name] == [
        others.get(other["name"], other) for other in empty.tables if other["name"] != name]


def test_compose_flow_changes_no_argument():
    tables = {
        "implement": {"model": "claude-opus-5-5", "inputs": ["plan_path"]},
        "security": {"prompt": {"path": ".unlit/prompts/security.md", "text": "Look for secrets."}, "after": "implement",
                     "inputs": ["branch"]},
        "build": {"run": ["make"], "after": "security"},
    }
    before = copy.deepcopy((TASK, CHECK_PHASES, tables))
    plan = composed(a_flow(tables=tables), CHECK_PHASES)
    table_of(plan, "implement")["inputs"].append("extra")
    table_of(plan, "security")["prompt"]["text"] = "changed"
    table_of(plan, "security")["inputs"].append("extra")
    table_of(plan, "build")["args"]["step_commands"].append("extra")
    table_of(plan, "recheck")["on_fail"]["max_loops"] = 5
    assert (TASK, CHECK_PHASES, tables) == before


UNKNOWN = ("names no built-in step and has no [step.{name}] table; the built-in steps are: explore, spec, validate_spec, "
           "plan, validate_plan, implement, review")
NOT_IN_FLOW = "is not a step of this flow"
NO_ANCHOR = "names no step of this flow; the steps are: {names}"
NOT_BEFORE = "must name a step that comes before '{name}'"
NO_ON_FAIL = "needs on_fail: say which step a failure goes back to"
ADVISORY_ON_FAIL = "does nothing on a step with blocks = false"
SEVEN = "explore, spec, validate_spec, plan, validate_plan, implement, review"


def pairs(problems):
    return [(problem.key, problem.message) for problem in problems]


@pytest.mark.parametrize("steps, problems", [
    pytest.param(("validate_plan", "plan"), [("steps[0]", "'validate_plan' needs the step 'plan' before it")],
                 id="validate_plan before plan"),
    pytest.param(("implement", "validate_spec"), [("steps[1]", "'validate_spec' needs the step 'spec' before it")],
                 id="validate_spec with no spec"),
    pytest.param(("plan", "validate_plan"), [], id="plan then validate_plan"),
])
def test_a_listed_validator_needs_its_subject_before_it(steps, problems):
    plan, found = compose_flow(TASK["phases"], (), a_flow(steps=steps))
    assert pairs(found) == problems
    assert (plan is None) == bool(problems)


@pytest.mark.parametrize("checks, flow, problems", [
    pytest.param((), a_flow(steps=("implement", "lint")), [("steps[1]", UNKNOWN.format(name="lint"))],
                 id="a name of steps with no table"),
    pytest.param(CHECK_PHASES, a_flow(steps=("implement", "fix")), [("steps[1]", UNKNOWN.format(name="fix"))],
                 id="fix in steps"),
    pytest.param((), a_flow(steps=("validate_plan", "plan")), [("steps[0]", "'validate_plan' needs the step 'plan' before it")],
                 id="a validator before its subject"),
    pytest.param((), a_flow(remove=["review"], tables={"review": {"instructions": "Be strict."}}),
                 [("step.review", NOT_IN_FLOW)], id="a table of a removed step"),
    pytest.param((), a_flow(remove=["plan"], tables={"validate_plan": {"model": "claude-opus-5-5"}}),
                 [("step.validate_plan", NOT_IN_FLOW)], id="a table of a left-out validator"),
    pytest.param((), a_flow(steps=("implement",), tables={"lint": LINT}), [("step.lint", NOT_IN_FLOW)],
                 id="a table of an own step not listed"),
    pytest.param((), a_flow(tables={"fix": {"instructions": "Keep it small."}}), [("step.fix", NOT_IN_FLOW)],
                 id="a table of fix with no checker"),
    pytest.param((), a_flow(remove=["review"], tables={"lint": {**LINT, "after": "review"}}),
                 [("step.lint.after", NO_ANCHOR.format(names="explore, spec, validate_spec, plan, validate_plan, implement"))],
                 id="after on a removed step"),
    pytest.param((), a_flow(tables={"a": {**LINT, "after": "b"}, "b": {**LINT, "after": "implement"}}),
                 [("step.a.after", NO_ANCHOR.format(names=SEVEN))], id="after on an own step written later"),
    pytest.param((), a_flow(tables={"implement": {"on_fail": "review"}}), [("step.implement.on_fail", NOT_BEFORE.format(name="implement"))],
                 id="on_fail naming a later step"),
    pytest.param((), a_flow(tables={"lint": {**LINT, "after": "implement", "on_fail": "lint"}}),
                 [("step.lint.on_fail", NOT_BEFORE.format(name="lint"))], id="on_fail naming the step itself"),
    pytest.param((), a_flow(tables={"implement": {"max_loops": 2}}), [("step.implement.max_loops", NO_ON_FAIL)],
                 id="max_loops alone on implement"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": {"max_loops": 2}}), [("step.fix.max_loops", NO_ON_FAIL)],
                 id="max_loops alone on fix"),
    pytest.param((), a_flow(tables={"lint": {**LINT, "after": "implement", "blocks": False, "on_fail": "review"}}),
                 [("step.lint.on_fail", ADVISORY_ON_FAIL)], id="on_fail on an advisory command step"),
    pytest.param((), a_flow(tables={"security": {**SECURITY, "blocks": False, "on_fail": "implement", "max_loops": 2}}),
                 [("step.security.on_fail", ADVISORY_ON_FAIL)], id="on_fail on an advisory agent step"),
    pytest.param((), a_flow(steps=("lint", "implement"), tables={"review": {"model": "claude-opus-5-5"},
                                                                "implement": {"on_fail": "review"}}),
                 [("steps[0]", UNKNOWN.format(name="lint")), ("step.review", NOT_IN_FLOW),
                  ("step.implement.on_fail", NOT_BEFORE.format(name="implement"))], id="problems in their order"),
])
def test_compose_flow_refuses(checks, flow, problems):
    plan, found = compose_flow(TASK["phases"], checks, flow)
    assert (plan, pairs(found)) == (None, problems)


QUICK = ["spec", "validate_spec", "plan", "validate_plan"]
NOT_PRODUCED = "'{input}' is produced by no step before '{name}'"
SKIPPED = "'{input}' may leave '{name}' no answer: plan_check skips it when the card has a validated plan"
ADVISORY = "'{input}' may leave '{name}' no answer: it does not block, so a failure gives none"
NOT_IN_REPAIR = ("'{input}' is not given to fix when it runs again after Integrate; fix may read: base_branch, branch, "
                 "checks, feedback, findings, protected, repo_docs, verification")
NO_INPUT = ("is no input; the inputs are: base_branch, branch, card, checks, conflict_files, explore, feedback, findings, "
            "merge_tip, parent_story, plan_hash, plan_path, protected, repo_docs, spec_path, verification")


@pytest.mark.parametrize("checks, flow, problems", [
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["plan_path"]}}),
                 [("step.implement.inputs[0]", NOT_PRODUCED.format(input="plan_path", name="implement"))],
                 id="a document no step writes"),
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["nonsense"]}}),
                 [("step.implement.inputs[0]", NO_INPUT)], id="no input at all"),
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["card", "review"]}}),
                 [("step.implement.inputs[1]", NOT_PRODUCED.format(input="review", name="implement"))],
                 id="a step after it"),
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["plan_hash", "spec_path"]}}),
                 [("step.implement.inputs[0]", NOT_PRODUCED.format(input="plan_hash", name="implement")),
                  ("step.implement.inputs[1]", NOT_PRODUCED.format(input="spec_path", name="implement"))],
                 id="each refused input by index"),
    pytest.param((), a_flow(tables={"security": {**SECURITY, "inputs": ["findings"]}}),
                 [("step.security.inputs[0]", NOT_PRODUCED.format(input="findings", name="security"))],
                 id="an own step reading findings with no checker"),
    pytest.param((), a_flow(tables={"lint": {"prompt": PROMPT, "after": "plan"},
                                    "implement": {"inputs": ["card", "lint"]}}),
                 [("step.implement.inputs[1]", SKIPPED.format(input="lint", name="implement"))],
                 id="an own step plan_check can skip"),
    pytest.param((), a_flow(tables={"implement": {"inputs": ["card", "spec"]}}),
                 [("step.implement.inputs[1]", SKIPPED.format(input="spec", name="implement"))],
                 id="the first step plan_check can skip"),
    pytest.param((), a_flow(tables={"review": {"inputs": ["validate_spec"]}}),
                 [("step.review.inputs[0]", SKIPPED.format(input="validate_spec", name="review"))],
                 id="validate_spec, which plan_check can skip"),
    pytest.param((), a_flow(tables={"implement": {"inputs": ["card", "mark_validated"]}}),
                 [("step.implement.inputs[1]", SKIPPED.format(input="mark_validated", name="implement"))],
                 id="the last step plan_check can skip, directly before docs_commit"),
    pytest.param((), a_flow(tables={"lint": {"prompt": PROMPT, "after": "spec"},
                                    "review": {"inputs": ["card", "lint"]}}),
                 [("step.review.inputs[1]", SKIPPED.format(input="lint", name="review"))],
                 id="an own step after spec"),
    pytest.param((), a_flow(tables={"lint": {"prompt": PROMPT, "after": "validate_spec"},
                                    "implement": {"inputs": ["lint"]}}),
                 [("step.implement.inputs[0]", SKIPPED.format(input="lint", name="implement"))],
                 id="an own step after validate_spec"),
    pytest.param((), a_flow(tables={"implement": {"inputs": ["card", "validate_plan"]}}),
                 [("step.implement.inputs[1]", SKIPPED.format(input="validate_plan", name="implement"))],
                 id="a built-in step plan_check can skip"),
    pytest.param((), a_flow(tables={"security": {**SECURITY, "blocks": False},
                                    "review": {"inputs": ["card", "security"]}}),
                 [("step.review.inputs[1]", ADVISORY.format(input="security", name="review"))],
                 id="an own agent step that does not block"),
    pytest.param((), a_flow(tables={"lint": {**LINT, "after": "implement", "blocks": False},
                                    "review": {"inputs": ["lint"]}}),
                 [("step.review.inputs[0]", ADVISORY.format(input="lint", name="review"))],
                 id="an own command step that does not block"),
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["card", "mark_in_progress"]}}),
                 [("step.implement.inputs[1]", ADVISORY.format(input="mark_in_progress", name="implement"))],
                 id="a best-effort built-in step"),
    pytest.param(CHECK_PHASES, a_flow(tables={"lint": {"prompt": PROMPT, "after": "review"},
                                              "fix": {"inputs": ["findings", "lint"]}}),
                 [("step.fix.inputs[1]", NOT_IN_REPAIR.format(input="lint"))],
                 id="fix reading a step the repair walk does not run"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": {"inputs": ["findings", "explore", "plan_hash"]}}),
                 [("step.fix.inputs[1]", NOT_IN_REPAIR.format(input="explore")),
                  ("step.fix.inputs[2]", NOT_IN_REPAIR.format(input="plan_hash"))],
                 id="fix reading what only the task walk gives"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": {"inputs": ["spec_path", "review"]}}),
                 [("step.fix.inputs[0]", NOT_IN_REPAIR.format(input="spec_path")),
                  ("step.fix.inputs[1]", NOT_IN_REPAIR.format(input="review"))],
                 id="fix reading a document path or a built-in step's answer"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": {"inputs": ["card", "findings", "parent_story"]}}),
                 [("step.fix.inputs[0]", NOT_IN_REPAIR.format(input="card")),
                  ("step.fix.inputs[2]", NOT_IN_REPAIR.format(input="parent_story"))],
                 id="fix reading the card, which the repair walk is not given"),
])
def test_written_inputs_are_judged_as_written(checks, flow, problems):
    plan, found = compose_flow(TASK["phases"], checks, flow)
    assert (plan, pairs(found)) == (None, problems)


def test_a_refused_validator_alone_does_not_raise():
    plan, found = compose_flow(TASK["phases"], (), a_flow(steps=("validate_plan",)))
    assert (plan, pairs(found)) == (None, [("steps[0]", "'validate_plan' needs the step 'plan' before it")])


def test_an_input_problem_follows_the_tables_other_problems():
    plan, found = compose_flow(TASK["phases"], (), a_flow(tables={"implement": {"on_fail": "review", "inputs": ["nonsense"]}}))
    assert (plan, pairs(found)) == (None, [("step.implement.on_fail", NOT_BEFORE.format(name="implement")),
                                           ("step.implement.inputs[0]", NO_INPUT)])


def test_the_inputs_of_a_table_not_in_the_flow_are_not_judged():
    plan, found = compose_flow(TASK["phases"], (), a_flow(remove=["review"], tables={"review": {"inputs": ["nonsense"]}}))
    assert (plan, pairs(found)) == (None, [("step.review", NOT_IN_FLOW)])


FIRST = ["card", "parent_story", "branch", "base_branch"]
EVERY_GATE = {**BUNDLED, **CHECKED}


def test_the_quick_flow():
    plan = composed(a_flow(remove=QUICK))
    assert names_of(plan) == ["worktree", "explore", "mark_in_progress", "implement", "review", "verify", "mark_done"]
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "inputs": FIRST,
                                           "notes": ["no_plan", "no_spec", "no_plan_hash"]}
    assert table_of(plan, "review") == {**BUNDLED["review"], "inputs": ["branch", "base_branch", "card", "parent_story"],
                                        "gates": ["review_blockers", "review_commits"], "notes": ["no_plan", "no_plan_hash"]}


def test_without_explore_spec_loses_the_input_and_is_told():
    plan = composed(a_flow(remove=["explore"]))
    assert table_of(plan, "spec") == {**BUNDLED["spec"], "inputs": ["card", "spec_path", "feedback"], "notes": ["no_explore"]}
    assert table_of(plan, "worktree") == {**BUNDLED["worktree"], "gates": ["verification"]}


def test_without_spec_the_plan_is_made_from_the_card():
    plan = composed(a_flow(remove=["spec"]))
    assert table_of(plan, "plan") == {**BUNDLED["plan"], "inputs": ["card", "parent_story", "plan_path", "feedback"],
                                      "notes": ["no_spec"]}
    assert table_of(plan, "validate_plan") == {**BUNDLED["validate_plan"], "inputs": ["card", "parent_story", "plan_path"],
                                               "notes": ["no_spec"]}
    assert table_of(plan, "docs_commit") == {**BUNDLED["docs_commit"], "step": "commit_plan"}
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "notes": ["no_spec"],
                                           "inputs": ["plan_path", "card", "parent_story", "branch", "base_branch", "plan_hash"]}
    assert table_of(plan, "review") == BUNDLED["review"]


def test_without_plan_the_spec_is_committed_and_the_tags_stay():
    plan = composed(a_flow(remove=["plan"]))
    names = names_of(plan)
    assert names[names.index("docs_commit") + 1] == "implement"
    assert table_of(plan, "docs_commit") == {**BUNDLED["docs_commit"], "step": "commit_spec"}
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "inputs": ["spec_path", "branch", "base_branch", "plan_hash"],
                                           "notes": ["no_plan"]}
    assert table_of(plan, "review") == {**BUNDLED["review"], "inputs": ["branch", "base_branch", "spec_path", "plan_hash"],
                                        "notes": ["no_plan"]}
    assert table_of(plan, "review")["gates"] == ["review_blockers", "review", "plan_hash"]


def test_without_verify_the_verification_gate_does_not_apply():
    plan = composed(a_flow(verify=False))
    assert table_of(plan, "explore")["gates"] == ["exploration_output"]
    assert not any("verification" in table.get("gates", ()) for table in plan.tables)


@pytest.mark.parametrize("tables, inputs", [
    pytest.param({}, [*FIRST, "feedback"], id="the bundled inputs"),
    pytest.param({"implement": {"inputs": ["card"]}}, ["card", "feedback"], id="written inputs"),
])
def test_an_on_fail_target_reads_feedback(tables, inputs):
    flow = a_flow(steps=("explore", "implement", "security_review"),
                  tables={**tables, "security_review": {"prompt": PROMPT, "on_fail": "implement"}})
    assert table_of(composed(flow), "implement")["inputs"] == inputs


def test_a_step_table_an_on_fail_names_is_not_given_feedback():
    flow = a_flow(tables={"lint": {**LINT, "after": "implement"}, "security": {**SECURITY, "on_fail": "lint"}})
    assert table_of(composed(flow), "lint") == {"name": "lint", "step": "run_commands",
                                                "args": {"step_commands": ["ruff check"]}, "gates": ["step_ok"]}


def test_a_spec_after_implement():
    plan = composed(a_flow(steps=("implement", "spec", "review")))
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "inputs": FIRST,
                                           "notes": ["no_plan", "no_spec", "no_plan_hash"]}
    assert table_of(plan, "docs_commit") == {**BUNDLED["docs_commit"], "step": "commit_spec"}
    assert table_of(plan, "review") == {**BUNDLED["review"], "inputs": ["branch", "base_branch", "spec_path", "plan_hash"],
                                        "notes": ["no_plan"]}


def test_a_step_with_its_own_prompt_is_adapted_and_not_told():
    plan = composed(a_flow(remove=QUICK, tables={"implement": {"prompt": PROMPT}}))
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "prompt": PROMPT, "inputs": FIRST,
                                           "notes": ["one_shot", "answer_implement"]}


def test_a_fitted_table_shares_nothing_with_the_bundled_one():
    before = copy.deepcopy(TASK)
    plan = composed(a_flow(remove=["explore", *QUICK]))
    table_of(plan, "review")["inputs"].append("extra")
    table_of(plan, "review")["gates"].append("extra")
    table_of(plan, "implement")["notes"].append("extra")
    table_of(plan, "worktree")["gates"].append("extra")
    assert TASK == before


@pytest.mark.parametrize("checks, flow, name, inputs, notes", [
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["card"]}}), "implement", ["card"], None,
                 id="a name no step produces"),
    pytest.param((), a_flow(tables={"implement": {"inputs": ["explore", "plan_hash"]}}), "implement",
                 ["explore", "plan_hash"], None, id="inputs produced before the step"),
    pytest.param((), a_flow(tables={"security": {**SECURITY, "inputs": ["implement", "spec_path"]}}), "security",
                 ["implement", "spec_path", "plan_hash"], ["one_shot", "trailer"], id="an earlier step's answer"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": {"inputs": ["findings", "branch"]}}), "fix",
                 ["findings", "branch", "feedback"], None, id="findings after check, and the feedback recheck sends back"),
    pytest.param((), a_flow(tables={"implement": {"inputs": ["card", "docs_commit"]}}), "implement",
                 ["card", "docs_commit"], None, id="docs_commit, which always runs, read after it"),
    pytest.param((), a_flow(tables={"spec": {"inputs": ["card", "plan_check"]}}), "spec",
                 ["card", "plan_check", "feedback"], None,
                 id="plan_check, which always runs, read after it, and the feedback validate_spec sends back"),
])
def test_written_inputs_are_kept_as_written(checks, flow, name, inputs, notes):
    table = table_of(composed(flow, checks), name)
    assert table["inputs"] == inputs
    assert ("notes" in table, table.get("notes")) == (notes is not None, notes)


@pytest.mark.parametrize("checks", [pytest.param((), id="no checker"), pytest.param(CHECK_PHASES, id="a checker")])
@pytest.mark.parametrize("remove", SUBSETS, ids=lambda subset: "remove " + (", ".join(subset) or "nothing"))
def test_verification_is_carried_while_verify_is_there(remove, checks):
    plan = composed(a_flow(remove=remove), checks)
    holders = [table["name"] for table in plan.tables if "verification" in table.get("gates", ())]
    assert holders == ["explore" if "explore" in names_of(plan) else "worktree"]


def expected_gates(name, names):
    gates = list(EVERY_GATE[name].get("gates", []))
    if name == "review" and "docs_commit" not in names:
        gates = ["review_commits" if gate == "review" else gate for gate in gates if gate != "plan_hash"]
    if name == "explore" and "verify" not in names:
        gates.remove("verification")
    if name == "worktree" and "explore" not in names and "verify" in names:
        gates.append("verification")
    return gates


@pytest.mark.parametrize("checks", [pytest.param((), id="no checker"), pytest.param(CHECK_PHASES, id="a checker")])
@pytest.mark.parametrize("verify", [pytest.param(True, id="verify"), pytest.param(False, id="no verify")])
@pytest.mark.parametrize("remove", SUBSETS, ids=lambda subset: "remove " + (", ".join(subset) or "nothing"))
def test_only_the_three_dependent_gates_ever_change(remove, verify, checks):
    plan = composed(a_flow(remove=remove, verify=verify), checks)
    names = names_of(plan)
    assert [table.get("gates", []) for table in plan.tables] == [expected_gates(name, names) for name in names]


OWN = {"prompt": PROMPT}
WRITTEN = {"instructions": "Be strict.", "model": "claude-opus-5-5", "timeout_minutes": 60}
AGENT_STEPS = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")


@pytest.mark.parametrize("checks, flow, name, notes", [
    pytest.param((), a_flow(remove=QUICK, tables={"security": SECURITY}), "security", ["one_shot"],
                 id="one_shot: an own step in a flow with no documents"),
    pytest.param((), a_flow(tables={"security": {"prompt": PROMPT, "after": "validate_plan"}}), "security",
                 ["one_shot", "no_commit"], id="no_commit: an own step before docs_commit"),
    pytest.param((), a_flow(tables={"spec": OWN}), "spec", ["one_shot", "no_commit", "writes_spec", "answer_spec"],
                 id="writes_spec and answer_spec"),
    pytest.param((), a_flow(tables={"plan": OWN}), "plan", ["one_shot", "no_commit", "writes_plan", "answer_plan"],
                 id="writes_plan and answer_plan"),
    pytest.param((), a_flow(tables={"security": SECURITY}), "security", ["one_shot", "trailer"],
                 id="trailer: an own step after docs_commit"),
    pytest.param((), a_flow(tables={"explore": OWN}), "explore", ["one_shot", "no_commit", "answer_explore"],
                 id="answer_explore"),
    pytest.param((), a_flow(tables={"validate_spec": OWN}), "validate_spec", ["one_shot", "no_commit", "answer_critic"],
                 id="answer_critic on validate_spec"),
    pytest.param((), a_flow(tables={"validate_plan": OWN}), "validate_plan", ["one_shot", "no_commit", "answer_critic"],
                 id="answer_critic on validate_plan"),
    pytest.param((), a_flow(tables={"implement": OWN}), "implement", ["one_shot", "trailer", "answer_implement"],
                 id="answer_implement"),
    pytest.param((), a_flow(tables={"review": OWN}), "review", ["one_shot", "trailer", "review_facts_tagged"],
                 id="review_facts_tagged"),
    pytest.param((), a_flow(remove=QUICK, tables={"review": OWN}), "review", ["one_shot", "review_facts"],
                 id="review_facts: the quick flow"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": OWN}), "fix", ["one_shot", "trailer", "fix_rules"],
                 id="fix_rules: with a checker"),
    pytest.param((), a_flow(steps=("implement", "review", "spec"), tables={"review": OWN}), "review",
                 ["one_shot", "no_commit"], id="a review before docs_commit"),
])
def test_the_notes_of_an_own_prompt(checks, flow, name, notes):
    assert table_of(composed(flow, checks), name)["notes"] == notes


@pytest.mark.parametrize("checks, flow, name, inputs", [
    pytest.param((), a_flow(tables={"security": {**SECURITY, "inputs": ["branch"]}}), "security", ["branch", "plan_hash"],
                 id="written inputs of an own step after implement gain it"),
    pytest.param((), a_flow(tables={"security": {"prompt": PROMPT, "after": "validate_plan", "inputs": ["branch"]}}),
                 "security", ["branch"], id="written inputs of an own step before docs_commit stay"),
    pytest.param((), a_flow(tables={"review": {"prompt": PROMPT, "inputs": ["branch", "plan_hash"]}}), "review",
                 ["branch", "plan_hash"], id="a review that reads it already is not given a second one"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": OWN}), "fix", [*CHECKED["fix"]["inputs"], "plan_hash"],
                 id="fix with its own prompt reads it too"),
])
def test_an_own_prompt_after_docs_commit_always_reads_plan_hash(checks, flow, name, inputs):
    assert table_of(composed(flow, checks), name)["inputs"] == inputs


def test_plan_hash_comes_before_the_feedback_an_on_fail_adds():
    plan = composed(a_flow(tables={"implement": {"prompt": PROMPT, "inputs": ["branch"]}, "review": {"on_fail": "implement"}}))
    assert table_of(plan, "implement")["inputs"] == ["branch", "plan_hash", "feedback"]
    assert table_of(plan, "implement")["notes"] == ["one_shot", "trailer", "answer_implement"]


@pytest.mark.parametrize("checks, steps", [
    pytest.param((), AGENT_STEPS, id="no checker"),
    pytest.param(CHECK_PHASES, (*AGENT_STEPS, "fix"), id="a checker"),
])
def test_a_built_in_prompt_in_the_built_in_flow_gets_no_note(checks, steps):
    plan = composed(a_flow(tables={name: dict(WRITTEN) for name in steps}), checks)
    assert [table["name"] for table in plan.tables if "notes" in table] == []


def test_the_notes_and_plan_hash_share_nothing_with_the_flow():
    written = {"prompt": PROMPT, "after": "implement", "inputs": ["branch"]}
    before = copy.deepcopy(written)
    plan = composed(a_flow(tables={"security": written}))
    table_of(plan, "security")["inputs"].append("extra")
    table_of(plan, "security")["notes"].append("extra")
    assert written == before
