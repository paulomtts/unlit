import copy

import pytest

from unlit.modules.workflow.application.logic.bundled_workflows import CHECK_PHASES, INTEGRATE, TASK, read_bundled
from unlit.modules.workflow.domain.declaration import Bundled, Registry, StepEntry
from unlit.modules.workflow.domain.errors import WorkflowDeclarationError
from unlit.modules.workflow.domain.phases import Goto, Step, Workflow
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    FixResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
)


def ensure_worktree(*args, **kwargs):
    raise AssertionError("a reader called ensure_worktree")


def set_card_status(*args, **kwargs):
    raise AssertionError("a reader called set_card_status")


def find_validated_plan(*args, **kwargs):
    raise AssertionError("a reader called find_validated_plan")


def mark_validated(*args, **kwargs):
    raise AssertionError("a reader called mark_validated")


def commit_documents(*args, **kwargs):
    raise AssertionError("a reader called commit_documents")


def run_suite(*args, **kwargs):
    raise AssertionError("a reader called run_suite")


def gate(*args, **kwargs):
    raise AssertionError("a reader called a gate")


def has_validated_plan(*args, **kwargs):
    raise AssertionError("a reader called has_validated_plan")


GATE_NAMES = (
    "exploration_output",
    "verification",
    "critic_blockers",
    "stale_branch",
    "implement_blocked",
    "review_blockers",
    "review",
    "plan_hash",
    "verification_passed",
    "merge_completed",
)

REGISTRY = Registry(
    steps={
        "ensure_worktree": StepEntry(ensure_worktree, {"fast_forward": (True, False)}),
        "set_card_status": StepEntry(set_card_status, {"status": ("in_progress", "done")}),
        "find_validated_plan": StepEntry(find_validated_plan),
        "mark_validated": StepEntry(mark_validated),
        "commit_documents": StepEntry(commit_documents),
        "run_suite": StepEntry(run_suite),
    },
    gates=dict.fromkeys(GATE_NAMES, gate),
    predicates={"has_validated_plan": has_validated_plan},
    results={
        "explore": ExploreResult,
        "critic": CriticResult,
        "spec": SpecResult,
        "plan": PlanResult,
        "implement": ImplementResult,
        "review": ReviewResult,
        "resolve": ResolveResult,
    },
)

TASK_PHASES = (
    "worktree",
    "explore",
    "mark_in_progress",
    "plan_check",
    "spec",
    "validate_spec",
    "plan",
    "validate_plan",
    "mark_validated",
    "docs_commit",
    "implement",
    "review",
    "verify",
    "mark_done",
)

VERIFY = {"name": "verify", "step": "run_suite", "gates": ["verification_passed"]}
TEXT = "must be a non-empty string"
TABLES = "must be a list of tables"
BOOLEAN = "must be a boolean"
NO_STEP = f"names no step; the steps are: {', '.join(sorted(REGISTRY.steps))}"
NO_GATE = f"names no gate; the gates are: {', '.join(sorted(GATE_NAMES))}"


def pairs(problems):
    return tuple((problem.key, problem.message) for problem in problems)


def problems_of(document):
    with pytest.raises(WorkflowDeclarationError) as raised:
        read_bundled(document, REGISTRY)
    return pairs(raised.value.problems)


def test_the_task_declaration_names_the_fourteen_phases_in_order():
    workflow = read_bundled(TASK, REGISTRY).workflow
    assert (workflow.name, workflow.phase_names) == ("task", TASK_PHASES)


def test_the_fixed_steps_are_read_as_the_steps_they_name():
    workflow = read_bundled(TASK, REGISTRY).workflow
    assert (workflow.phase("worktree"), workflow.phase("verify")) == (
        Step("worktree", ensure_worktree, args={"fast_forward": True}),
        Step("verify", run_suite, gates=(gate,)),
    )


def test_only_worktree_and_verify_are_fixed():
    assert read_bundled(TASK, REGISTRY).fixed == frozenset({"worktree", "verify"})
    assert [table["name"] for table in TASK["phases"] if "fixed" in table] == ["worktree", "verify"]


def test_integrate_is_resolve_then_verify_with_nothing_fixed():
    bundled = read_bundled(INTEGRATE, REGISTRY)
    assert (bundled.workflow.name, bundled.workflow.phase_names, bundled.fixed) == (
        "integrate", ("resolve", "verify"), frozenset())
    assert [table["name"] for table in INTEGRATE["phases"] if "fixed" in table] == []


def test_verify_is_the_same_table_in_both_but_fixed_only_in_task():
    in_task = next(table for table in TASK["phases"] if table["name"] == "verify")
    in_integrate = next(table for table in INTEGRATE["phases"] if table["name"] == "verify")
    assert ({key: value for key, value in in_task.items() if key != "fixed"}, in_integrate) == (VERIFY, VERIFY)


def test_a_bundled_declaration_with_a_problem_raises_every_problem():
    document = {"name": "task", "phases": [VERIFY, {"name": "explore_more", "step": "nope"}, {"step": "run_suite"}]}
    assert problems_of(document) == (("phases[1].step", NO_STEP), ("phases[2].name", "is required"))


@pytest.mark.parametrize("value", ["yes", 1, 0, None], ids=["text", "one", "zero", "none"])
def test_a_fixed_that_is_not_a_boolean_is_a_problem(value):
    assert problems_of({"name": "task", "phases": [{**VERIFY, "fixed": value}]}) == (("phases[0].fixed", BOOLEAN),)


def test_a_fixed_that_is_false_is_accepted_and_not_fixed():
    assert read_bundled({"name": "task", "phases": [{**VERIFY, "fixed": False}]}, REGISTRY) == Bundled(
        Workflow("task", (Step("verify", run_suite, gates=(gate,)),)), frozenset())


@pytest.mark.parametrize("document, expected", [
    pytest.param(["task"], (("", "must be a table"),), id="a list"),
    pytest.param("task", (("", "must be a table"),), id="a string"),
    pytest.param({"name": "task"}, (("phases", TABLES),), id="no phases"),
    pytest.param({"name": "task", "phases": (VERIFY,)}, (("phases", TABLES),), id="phases a tuple"),
    pytest.param({"name": "task", "phases": ({"step": "nope"},)}, (("phases", TABLES),), id="tables of a tuple unread"),
    pytest.param({"name": "task", "phases": {"verify": VERIFY}}, (("phases", TABLES),), id="phases a table"),
    pytest.param({"phases": [VERIFY]}, (("name", TEXT),), id="no name"),
    pytest.param({"name": "", "phases": [VERIFY]}, (("name", TEXT),), id="empty name"),
    pytest.param({"name": 3, "phases": [VERIFY]}, (("name", TEXT),), id="name not a string"),
    pytest.param({"phases": "x"}, (("name", TEXT), ("phases", TABLES)), id="neither"),
])
def test_a_document_that_is_not_a_declaration_is_refused(document, expected):
    assert problems_of(document) == expected


def test_a_problem_with_no_key_reads_as_its_message_alone():
    with pytest.raises(WorkflowDeclarationError, match=r"^must be a table$"):
        read_bundled("task", REGISTRY)


def test_a_phase_that_is_not_a_table_is_one_problem():
    assert problems_of({"name": "task", "phases": [VERIFY, "worktree"]}) == (("phases[1]", "must be a table"),)


def test_the_documents_problems_come_before_each_tables_and_fixed_comes_last():
    document = {"name": "", "phases": [
        {"name": "a", "step": "nope", "fixed": "yes"},
        {"name": "b", "step": "run_suite", "gates": ["nope"], "fixed": 1},
    ]}
    assert problems_of(document) == (
        ("name", TEXT),
        ("phases[0].step", NO_STEP),
        ("phases[0].fixed", BOOLEAN),
        ("phases[1].gates[0]", NO_GATE),
        ("phases[1].fixed", BOOLEAN),
    )


def test_an_empty_list_of_phases_is_read_as_no_phases():
    assert read_bundled({"name": "task", "phases": []}, REGISTRY) == Bundled(Workflow("task", ()), frozenset())


def test_reading_leaves_the_document_as_it_was():
    task_before, integrate_before = copy.deepcopy(TASK), copy.deepcopy(INTEGRATE)
    read_bundled(TASK, REGISTRY)
    read_bundled(INTEGRATE, REGISTRY)
    assert (TASK, INTEGRATE) == (task_before, integrate_before)


def run_check(*args, **kwargs):
    raise AssertionError("a reader called run_check")


def check_is_clean(*args, **kwargs):
    raise AssertionError("a reader called check_is_clean")


CHECKED_REGISTRY = Registry(
    steps={**REGISTRY.steps, "run_check": StepEntry(run_check)},
    gates={**REGISTRY.gates, **dict.fromkeys(("no_findings", "protected_untouched", "fix_committed"), gate)},
    predicates={**REGISTRY.predicates, "check_is_clean": check_is_clean},
    results={**REGISTRY.results, "fix": FixResult},
)


def test_the_check_phases_are_check_fix_recheck():
    check_before, task_before = copy.deepcopy(CHECK_PHASES), copy.deepcopy(TASK)
    bundled = read_bundled({"name": "check", "phases": CHECK_PHASES}, CHECKED_REGISTRY)
    assert bundled.workflow.phase_names == ("check", "fix", "recheck")
    assert bundled.fixed == frozenset()
    assert [table for table in CHECK_PHASES if "fixed" in table] == []
    assert bundled.workflow.phase("recheck").on_fail == Goto("fix", 1)
    assert (CHECK_PHASES, TASK) == (check_before, task_before)
