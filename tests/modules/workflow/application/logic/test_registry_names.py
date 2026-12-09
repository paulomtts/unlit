import pytest

from unlit.modules.workflow.application.logic.gates import (
    critic_blockers_gate,
    exploration_output_gate,
    implement_blocked_gate,
    plan_hash_gate,
    plan_hash_gate_adapter,
    review_blockers_gate,
    review_commits_gate,
    review_gate,
    stale_branch_gate,
    step_ok_gate,
    verification_gate,
    verification_passed_gate,
)
from unlit.modules.workflow.application.logic.plan_check import has_validated_plan
from unlit.modules.workflow.application.logic.registry_names import GATES, PREDICATES, RESULTS
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
    StepResult,
)

NAMED_GATES = {
    "exploration_output": exploration_output_gate,
    "verification": verification_gate,
    "critic_blockers": critic_blockers_gate,
    "stale_branch": stale_branch_gate,
    "implement_blocked": implement_blocked_gate,
    "review_blockers": review_blockers_gate,
    "review": review_gate,
    "review_commits": review_commits_gate,
    "verification_passed": verification_passed_gate,
    "step_ok": step_ok_gate,
}
NOT_PLAIN = ("merge_completed", "no_findings", "protected_untouched", "fix_committed", "check_is_clean", "fix")


def test_the_gates_are_the_plain_gate_functions():
    assert set(GATES) == {*NAMED_GATES, "plan_hash"}
    assert all(name + "_gate" == gate.__name__ for name, gate in NAMED_GATES.items())
    assert [name for name, gate in NAMED_GATES.items() if GATES[name] is not gate] == []
    assert (GATES["plan_hash"] is plan_hash_gate_adapter, GATES["plan_hash"] is plan_hash_gate) == (True, False)


def test_the_predicates_and_results_are_these():
    assert dict(PREDICATES) == {"has_validated_plan": has_validated_plan}
    assert PREDICATES["has_validated_plan"] is has_validated_plan
    assert dict(RESULTS) == {
        "explore": ExploreResult,
        "critic": CriticResult,
        "spec": SpecResult,
        "plan": PlanResult,
        "implement": ImplementResult,
        "review": ReviewResult,
        "resolve": ResolveResult,
        "step": StepResult,
    }


def test_no_bound_method_or_check_name_is_a_plain_name():
    assert [name for name in NOT_PLAIN if name in GATES or name in PREDICATES or name in RESULTS] == []


@pytest.mark.parametrize("table", [GATES, PREDICATES, RESULTS])
def test_the_plain_names_are_read_only(table):
    with pytest.raises(TypeError):
        table["stray"] = has_validated_plan
