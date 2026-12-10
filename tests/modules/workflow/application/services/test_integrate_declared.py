"""Integration: the `integrate` workflow the wired program declares, `resolve` then `verify`, its gates and its prompt."""

import inspect
import json
from collections.abc import Callable, Mapping

from tests.modules.workflow.application.wired import Declared, declared_parts, wired
from unlit.modules.workflow.application.logic.gates import verification_passed_gate
from unlit.modules.workflow.application.logic.prompt import INPUT_PRODUCERS, render_prompt
from unlit.modules.workflow.domain.phases import AgentPhase, Retry, Step
from unlit.modules.workflow.domain.results import ResolveResult

RESOLVE_INPUTS = ("branch", "base_branch", "merge_tip", "conflict_files", "verification")
SUITE = ["uv run pytest"]
INTEGRATION_BRANCH = "m5-integrate"
BASE_BRANCH = "main"
MERGE_TIP = "m5/story-the-resolver-5216cbee"
CONFLICT_FILES = ["unlit/modules/workflow/application/logic/prompt.py", "docs/notes with space.md"]
GREEN = {"passed": True, "verified": [], "detail": ""}


def built() -> Declared:
    """The declared workflows of a new wired program, with the services they are bound to."""
    return declared_parts(wired())


def bind(gate: Callable[..., object], values: Mapping[str, object]) -> dict[str, object]:
    """The keyword arguments `gate` takes from `values`, by parameter name: a parameter with no default must be a key of
    `values` (`KeyError` otherwise); one with a default is taken only when it is."""
    parameters = inspect.signature(gate).parameters.values()
    return {p.name: values[p.name] for p in parameters if p.name in values or p.default is inspect.Parameter.empty}


def test_integrate_is_resolve_then_verify_with_no_worktree_phase():
    integrate = built().service.integrate()
    assert integrate.name == "integrate"
    assert tuple((phase.name, type(phase)) for phase in integrate.phases) == (("resolve", AgentPhase), ("verify", Step))
    assert integrate.phase_names == ("resolve", "verify")
    assert "worktree" not in integrate.phase_names


def test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts():
    parts = built()
    integrate = parts.service.integrate()
    phase = integrate.phase("resolve")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "resolver"
    assert phase.inputs == RESOLVE_INPUTS
    assert phase.result is ResolveResult
    assert phase.gates == (parts.merge_gate.merge_completed_gate,)
    assert phase.writes is None
    assert phase.retry == Retry(2, ("gate_failed", "schema_invalid"))


def test_verify_is_shaped_exactly_like_the_task_workflows_verify():
    parts = built()
    integrate = parts.service.integrate()
    phase = integrate.phase("verify")
    assert isinstance(phase, Step)
    assert phase.run == parts.verify.run_suite
    assert phase.gates == (verification_passed_gate,)
    assert dict(phase.args) == {}
    assert phase.best_effort is False
    assert phase.when is None
    assert phase.skip_to is None
    assert phase == parts.service.task().phase("verify")


def test_no_resolve_input_is_produced_by_another_phase():
    integrate = built().service.integrate()
    assert integrate.phase("resolve").inputs == RESOLVE_INPUTS
    assert not set(RESOLVE_INPUTS) & set(INPUT_PRODUCERS)


def test_the_workflow_still_holds_exactly_the_gates_this_suite_covers():
    parts = built()
    integrate = parts.service.integrate()
    assert [(phase.name, gate) for phase in integrate.phases for gate in phase.gates] == [
        ("resolve", parts.merge_gate.merge_completed_gate),
        ("verify", verification_passed_gate),
    ]


def test_the_verification_gate_passes_a_green_suite_on_the_verify_phase():
    integrate = built().service.integrate()
    gate = integrate.phase("verify").gates[0]
    resolved = ResolveResult(resolved=True, summary="kept both stories' edits in both files").model_dump(mode="json")
    values = {"resolve": resolved, "result": GREEN, "verify": GREEN}
    assert gate(**bind(gate, values)) is None


def test_every_resolve_input_renders_through_the_shipped_table():
    integrate = built().service.integrate()
    context = {
        "branch": INTEGRATION_BRANCH,
        "base": BASE_BRANCH,
        "merge_tip": MERGE_TIP,
        "conflict_files": list(CONFLICT_FILES),
        "commands": list(SUITE),
    }
    rendered = render_prompt(integrate.phase("resolve"), context)
    assert rendered.inputs == RESOLVE_INPUTS
    assert rendered.text.startswith("# phase: resolve\n# role: resolver\n")
    bodies = dict(rendered.sections)
    assert bodies["branch"] == INTEGRATION_BRANCH
    assert bodies["base_branch"] == BASE_BRANCH
    assert bodies["merge_tip"] == MERGE_TIP
    assert json.loads(bodies["conflict_files"]) == CONFLICT_FILES
    assert json.loads(bodies["verification"]) == SUITE
