"""The plain functions and result classes a workflow declaration may name, by name, read-only; bound methods and the
names only a checked workflow may use are not here."""

from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import Any

from unlit.modules.workflow.application.logic.gates import (
    critic_blockers_gate,
    exploration_output_gate,
    implement_blocked_gate,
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

GATES: Mapping[str, Callable[..., Any]] = MappingProxyType({
    "exploration_output": exploration_output_gate,
    "verification": verification_gate,
    "critic_blockers": critic_blockers_gate,
    "stale_branch": stale_branch_gate,
    "implement_blocked": implement_blocked_gate,
    "review_blockers": review_blockers_gate,
    "review": review_gate,
    "review_commits": review_commits_gate,
    "verification_passed": verification_passed_gate,
    "plan_hash": plan_hash_gate_adapter,
    "step_ok": step_ok_gate,
})
"""The plain gate functions, by the name a declaration gives them."""

PREDICATES: Mapping[str, Callable[..., bool]] = MappingProxyType({
    "has_validated_plan": has_validated_plan,
})
"""The plain `when` predicates, by the name a declaration gives them."""

RESULTS: Mapping[str, type] = MappingProxyType({
    "explore": ExploreResult,
    "critic": CriticResult,
    "spec": SpecResult,
    "plan": PlanResult,
    "implement": ImplementResult,
    "review": ReviewResult,
    "resolve": ResolveResult,
    "step": StepResult,
})
"""The agent phases' result records, by the name a declaration gives them."""
