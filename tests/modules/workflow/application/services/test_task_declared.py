"""Integration: the `task` workflow the wired program declares, its fourteen phases, the steps they are bound to, their
gates over real dumped results, and the review brief it renders."""

import inspect
from collections.abc import Callable, Mapping
from types import SimpleNamespace
from typing import Any

import pytest

from tests.modules.workflow.application.wired import WT, Declared, declared_parts, wired
from unlit.modules.workflow.application.logic.gates import (
    critic_blockers_gate,
    exploration_output_gate,
    implement_blocked_gate,
    plan_hash_gate,
    plan_hash_gate_adapter,
    review_blockers_gate,
    review_gate,
    stale_branch_gate,
    verification_gate,
    verification_passed_gate,
)
from unlit.modules.workflow.application.logic.plan_check import has_validated_plan
from unlit.modules.workflow.application.logic.prompt import render_prompt
from unlit.modules.workflow.domain.phases import AgentPhase, Retry, Step, Workflow
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ReviewResult,
    SpecResult,
    Verification,
)

EXPECTED_PHASES = (
    ("worktree", Step),
    ("explore", AgentPhase),
    ("mark_in_progress", Step),
    ("plan_check", Step),
    ("spec", AgentPhase),
    ("validate_spec", AgentPhase),
    ("plan", AgentPhase),
    ("validate_plan", AgentPhase),
    ("mark_validated", Step),
    ("docs_commit", Step),
    ("implement", AgentPhase),
    ("review", AgentPhase),
    ("verify", Step),
    ("mark_done", Step),
)
PHASE_NAMES = tuple(name for name, _ in EXPECTED_PHASES)

GATED_PHASES = [
    ("explore", exploration_output_gate),
    ("explore", verification_gate),
    ("validate_spec", critic_blockers_gate),
    ("validate_plan", critic_blockers_gate),
    ("docs_commit", stale_branch_gate),
    ("implement", implement_blocked_gate),
    ("review", review_blockers_gate),
    ("review", review_gate),
    ("review", plan_hash_gate_adapter),
    ("verify", verification_passed_gate),
]

SUITE = ["uv run pytest"]
PLAN_HASH = "a1b2c3d4"
BRANCH = "m2/task-implement-critic-e5c05fd2"
BASE_BRANCH = "m2/story-result-contract"
SPEC_PATH = "docs/superpowers/specs/implement-critic-e5c05fd2.md"
PLAN_PATH = "docs/superpowers/plans/implement-critic-e5c05fd2.md"
REAL_SUMMARY = (
    "walk.bind_arguments binds gate parameters by name out of the table "
    "walk._gate_values builds, so every gate in TASK has to name keys that "
    "table actually holds."
)
CONTEXT: dict[str, Any] = {
    "branch": BRANCH,
    "base_branch": BASE_BRANCH,
    "suite_cmds": list(SUITE),
    "allow_no_verification": False,
    "caller_provided": False,
    "provided_verification": None,
}


def built() -> Declared:
    """The declared workflows of a new wired program, with the services they are bound to."""
    return declared_parts(wired())


def task() -> Workflow:
    """The `task` workflow, with no cap on fixes, of a new wired program."""
    return built().service.task()


def bind(gate: Callable[..., object], values: Mapping[str, object]) -> dict[str, object]:
    """The keyword arguments `gate` takes from `values`, by parameter name: a parameter with no default must be a key of
    `values` (`KeyError` otherwise); one with a default is taken only when it is."""
    parameters = inspect.signature(gate).parameters.values()
    return {p.name: values[p.name] for p in parameters if p.name in values or p.default is inspect.Parameter.empty}


def explore_result(full_suite: list[str] | None = None) -> dict[str, Any]:
    return ExploreResult(
        refused=False,
        reason=None,
        summary=REAL_SUMMARY,
        verification=Verification(full_suite=list(SUITE if full_suite is None else full_suite), typecheck="", lint=[]),
    ).model_dump(mode="json")


def critic_result(blockers: bool = False) -> dict[str, Any]:
    return CriticResult(
        blockers=blockers, reason="the plan skips the read shim" if blockers else None, summary=REAL_SUMMARY
    ).model_dump(mode="json")


def implement_result(blocked: bool = False) -> dict[str, Any]:
    return ImplementResult(
        blocked=blocked,
        blocked_reason="the baseline suite was already red: 3 failed" if blocked else None,
        resumed=False,
        plan_hash=PLAN_HASH,
        report=REAL_SUMMARY,
    ).model_dump(mode="json")


def review_result(commit_count: int = 3, tagged_count: int = 3, plan_hash: str = PLAN_HASH) -> dict[str, Any]:
    return ReviewResult(
        findings=[],
        unresolved_blockers=[],
        fix_summary="nothing needed fixing",
        porcelain="",
        commit_count=commit_count,
        tagged_count=tagged_count,
        plan_hash=plan_hash,
    ).model_dump(mode="json")


def phase_results() -> dict[str, Any]:
    """What each phase leaves on a healthy run: an agent phase its result model's JSON dump, a step the mapping it
    returns; `worktree` and `mark_validated` leave nothing a gate reads."""
    return {
        "explore": explore_result(),
        "mark_in_progress": {"status": "in_progress"},
        "plan_check": {"found": False},
        "spec": SpecResult(path=SPEC_PATH, note=None).model_dump(mode="json"),
        "validate_spec": critic_result(),
        "plan": PlanResult(path=PLAN_PATH, self_reviewed=True, note=None).model_dump(mode="json"),
        "validate_plan": critic_result(),
        "docs_commit": {"plan_hash": PLAN_HASH},
        "implement": implement_result(),
        "review": review_result(),
        "verify": {"passed": True, "detail": ""},
    }


def values_for(phase_name: str, result: Any = None) -> dict[str, Any]:
    """The table a gate of `phase_name` binds from: `CONTEXT`, every earlier phase's result under its name, then the
    phase's own result, `result` when given, under `result` and under the phase's name."""
    results = phase_results()
    own = results[phase_name] if result is None else result
    earlier = {name: results[name] for name in PHASE_NAMES[: PHASE_NAMES.index(phase_name)] if name in results}
    return {**CONTEXT, **earlier, "result": own, phase_name: own}


def held_gate(phase_name: str, name: str) -> Callable[..., Any]:
    """The gate named `name` that the declared phase `phase_name` of a new wired program's `task` holds."""
    return next(gate for gate in task().phase(phase_name).gates if gate.__name__ == name)


HEALTHY = [pytest.param(name, gate, id=f"{gate.__name__} passes on {name}") for name, gate in GATED_PHASES]


def test_task_has_the_fourteen_phases_in_order():
    workflow = task()
    assert workflow.name == "task"
    assert tuple((phase.name, type(phase)) for phase in workflow.phases) == EXPECTED_PHASES


TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
INTEGRATE_DIGEST = "cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1"


def test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had():
    service = built().service
    workflow = service.task()
    assert workflow.phase_names == PHASE_NAMES
    assert service.task() == workflow
    assert service.task(None) == workflow
    assert workflow.digest() == TASK_DIGEST
    assert service.integrate().digest() == INTEGRATE_DIGEST


def test_the_worktree_phase_is_the_real_worktree_step():
    parts = built()
    phase = parts.service.task().phase("worktree")
    assert isinstance(phase, Step)
    assert phase.run == parts.worktree.ensure
    assert dict(phase.args) == {"fast_forward": True}


def test_no_agent_phase_precedes_the_worktree_phase():
    workflow = task()
    names = list(workflow.phase_names)
    agent_indexes = [index for index, phase in enumerate(workflow.phases) if isinstance(phase, AgentPhase)]
    assert "worktree" in names
    assert len(agent_indexes) == 7
    assert names.index("worktree") < min(agent_indexes)


def test_the_task_digest_did_not_change():
    parts = built()
    workflow = parts.service.task()
    assert workflow.digest() == TASK_DIGEST
    assert workflow.phase("plan_check").run == parts.plan_check.find_validated_plan
    assert "card_details" in inspect.signature(workflow.phase("plan_check").run).parameters


def test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists():
    parts = built()
    phase = parts.service.task().phase("plan_check")
    assert isinstance(phase, Step)
    assert phase.run == parts.plan_check.find_validated_plan
    assert phase.when is has_validated_plan
    assert phase.skip_to == "docs_commit"


def test_docs_commit_sits_between_the_marker_and_the_coder():
    parts = built()
    workflow = parts.service.task()
    phase = workflow.phase("docs_commit")
    assert isinstance(phase, Step)
    assert phase.run == parts.docs_commit.commit_documents
    assert dict(phase.args) == {}
    assert phase.gates == (stale_branch_gate,)
    assert phase.best_effort is False
    assert phase.when is None
    assert phase.skip_to is None
    names = workflow.phase_names
    assert names.index("mark_validated") < names.index("docs_commit") < names.index("implement")


def test_docs_commit_takes_discarded_from_the_plan_check_result():
    w = wired(files={WT / SPEC_PATH: "# spec\n", WT / PLAN_PATH: "# plan\n"}, folders=[WT])
    run = declared_parts(w).service.task().phase("docs_commit").run
    answer = {"found": False, "path": "", "validated": False, "discarded": 5}

    with pytest.raises(ValueError, match="for discarded, got 5") as raised:
        run(card_details=SimpleNamespace(title="Commit the deletions"), spec_path=SPEC_PATH, plan_path=PLAN_PATH,
            worktree=str(WT), base_branch=BASE_BRANCH, plan_check=answer)

    assert inspect.signature(run).parameters["plan_check"].default is None
    assert str(raised.value) == "docs_commit.commit_documents needs a list of worktree-relative paths for discarded, got 5"
    assert w.fakes.git.calls == []


def test_mark_validated_stamps_the_plan_between_validation_and_implement():
    parts = built()
    workflow = parts.service.task()
    phase = workflow.phase("mark_validated")
    assert isinstance(phase, Step)
    assert phase.run == parts.plan_check.mark_validated
    assert dict(phase.args) == {}
    assert phase.gates == ()
    assert phase.best_effort is False
    assert phase.when is None
    assert phase.skip_to is None
    names = workflow.phase_names
    assert names.index("validate_plan") < names.index("mark_validated") < names.index("implement")


@pytest.mark.parametrize("phase_name, status", [
    pytest.param("mark_in_progress", "in_progress", id="mark_in_progress sets in_progress at best effort"),
    pytest.param("mark_done", "done", id="mark_done sets done at best effort"),
])
def test_the_rollup_phases_are_best_effort_with_their_status(phase_name, status):
    parts = built()
    phase = parts.service.task().phase(phase_name)
    assert isinstance(phase, Step)
    assert (phase.run, dict(phase.args), phase.best_effort) == (parts.rollup.set_status, {"status": status}, True)


def test_verify_runs_the_suite_and_gates_on_it_passing():
    parts = built()
    phase = parts.service.task().phase("verify")
    assert isinstance(phase, Step)
    assert phase.run == parts.verify.run_suite
    assert phase.gates == (verification_passed_gate,)
    assert dict(phase.args) == {}
    assert phase.best_effort is False


def test_explore_carries_both_gates_and_its_retry_policy():
    phase = task().phase("explore")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "explorer"
    assert phase.inputs == ("card", "parent_story", "repo_docs", "verification")
    assert phase.result is ExploreResult
    assert phase.gates == (exploration_output_gate, verification_gate)
    assert phase.retry == Retry(2, ("schema_invalid", "gate_failed"))


def test_spec_declares_the_spec_result_and_still_writes_the_specs_document():
    phase = task().phase("spec")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "spec_author"
    assert phase.inputs == ("card", "explore", "spec_path", "feedback")
    assert phase.result is SpecResult
    assert phase.writes == "docs/superpowers/specs/{stem}.md"
    assert phase.gates == ()
    assert phase.retry is None


def test_plan_declares_the_plan_result_and_writes_the_plans_document():
    phase = task().phase("plan")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "planner"
    assert phase.result is PlanResult
    assert phase.writes == "docs/superpowers/plans/{stem}.md"
    assert phase.gates == ()
    assert phase.retry is None


def test_every_agent_phase_declares_a_result():
    agent_phases = [phase for phase in task().phases if isinstance(phase, AgentPhase)]
    assert len(agent_phases) == 7
    assert [phase.name for phase in agent_phases if phase.result is None] == []


def test_review_carries_its_three_gates_blockers_first():
    phase = task().phase("review")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "reviewer"
    assert phase.result is ReviewResult
    assert phase.gates == (review_blockers_gate, review_gate, plan_hash_gate_adapter)
    assert phase.inputs == ("branch", "base_branch", "plan_path", "plan_hash")


def test_the_plan_hash_gate_is_the_adapter_not_the_bare_gate():
    gates = task().phase("review").gates
    assert plan_hash_gate_adapter in gates
    assert plan_hash_gate not in gates
    assert plan_hash_gate_adapter is not plan_hash_gate


def test_implement_is_handed_the_plan_hash_last_after_the_documents():
    phase = task().phase("implement")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "coder"
    assert phase.result is ImplementResult
    assert phase.inputs == ("plan_path", "spec_path", "branch", "base_branch", "plan_hash")
    assert phase.gates == (implement_blocked_gate,)
    assert phase.retry is None


def test_no_phase_declares_plan_hash_before_docs_commit_runs():
    workflow = task()
    names = workflow.phase_names
    declaring = [phase.name for phase in workflow.phases if isinstance(phase, AgentPhase) and "plan_hash" in phase.inputs]
    assert declaring == ["implement", "review"]
    assert all(names.index("docs_commit") < names.index(name) for name in declaring)


def test_both_validation_phases_declare_the_same_critic_model():
    workflow = task()
    spec_phase = workflow.phase("validate_spec")
    plan_phase = workflow.phase("validate_plan")
    assert isinstance(spec_phase, AgentPhase) and isinstance(plan_phase, AgentPhase)
    assert spec_phase.result is plan_phase.result is CriticResult


@pytest.mark.parametrize("phase_name, inputs", [
    pytest.param("validate_spec", ("card", "spec_path"), id="validate_spec reads the card and the spec"),
    pytest.param("validate_plan", ("spec_path", "plan_path"), id="validate_plan reads the spec and the plan"),
])
def test_each_critic_phase_declares_the_inputs_its_brief_may_name(phase_name, inputs):
    assert task().phase(phase_name).inputs == inputs


def test_the_workflow_still_holds_exactly_the_gates_this_suite_covers():
    assert [(phase.name, gate) for phase in task().phases for gate in phase.gates] == GATED_PHASES


@pytest.mark.parametrize("phase_name, gate", HEALTHY)
def test_every_gate_passes_on_a_healthy_run(phase_name, gate):
    assert gate in task().phase(phase_name).gates
    assert gate(**bind(gate, values_for(phase_name))) is None


def test_review_gate_reads_a_real_dumped_zero_commit_count_and_blocks():
    gate = held_gate("review", "review_gate")
    verdict = gate(**bind(gate, values_for("review", review_result(commit_count=0, tagged_count=0))))
    assert verdict["blocked"] == "implement"
    assert "no commits on top of m2/story-result-contract" in verdict["detail"]


def test_review_gate_reads_a_real_dumped_untagged_count_and_blocks():
    gate = held_gate("review", "review_gate")
    verdict = gate(**bind(gate, values_for("review", review_result(commit_count=3, tagged_count=1))))
    assert verdict["blocked"] == "implement"
    assert "only 1 of 3 commits" in verdict["detail"]


def test_the_plan_hash_gate_compares_the_recorded_hash_to_the_review_hash():
    gate = held_gate("review", "plan_hash_gate_adapter")
    values = values_for("review", review_result(commit_count=1, tagged_count=1, plan_hash="0badcafe"))
    assert values["docs_commit"] == {"plan_hash": PLAN_HASH}
    verdict = gate(**bind(gate, values))
    assert set(verdict) == {"warn"}
    assert PLAN_HASH in verdict["warn"] and "0badcafe" in verdict["warn"]


def test_exploration_output_gate_matches_a_caller_provided_suite():
    gate = held_gate("explore", "exploration_output_gate")
    values = values_for("explore") | {"provided_verification": {"fullSuite": list(SUITE)}}
    assert gate(**bind(gate, values)) is None


def test_exploration_output_gate_still_catches_an_implausible_dumped_suite():
    gate = held_gate("explore", "exploration_output_gate")
    verdict = gate(**bind(gate, values_for("explore", explore_result(full_suite=["a"]))))
    assert "implausible command" in verdict["detail"]


@pytest.mark.parametrize("phase_name", [
    pytest.param("validate_spec", id="critic_blockers_gate blocks on validate_spec"),
    pytest.param("validate_plan", id="critic_blockers_gate blocks on validate_plan"),
])
def test_critic_blockers_gate_fires_on_both_validation_phases(phase_name):
    gate = held_gate(phase_name, "critic_blockers_gate")
    verdict = gate(**bind(gate, values_for(phase_name, critic_result(blockers=True))))
    assert verdict == {"blocked": "validation", "detail": "the plan skips the read shim"}


def test_verification_passed_gate_blocks_a_red_suite_on_the_verify_phase():
    gate = held_gate("verify", "verification_passed_gate")
    verdict = gate(**bind(gate, values_for("verify", {"passed": False, "detail": "2 failed, 0 passed"})))
    assert verdict == {"blocked": "verification", "detail": "2 failed, 0 passed"}


def test_implement_blocked_gate_reads_a_real_dumped_blocked_result_and_blocks():
    gate = held_gate("implement", "implement_blocked_gate")
    verdict = gate(**bind(gate, values_for("implement", implement_result(blocked=True))))
    assert verdict == {"blocked": "implement", "detail": "the baseline suite was already red: 3 failed"}


def test_the_real_review_brief_carries_the_hash_docs_commit_recorded():
    context = {"branch": BRANCH, "base": BASE_BRANCH, "plan_path": PLAN_PATH, "docs_commit": {"plan_hash": PLAN_HASH}}
    rendered = render_prompt(task().phase("review"), context)
    assert dict(rendered.sections)["plan_hash"] == PLAN_HASH
