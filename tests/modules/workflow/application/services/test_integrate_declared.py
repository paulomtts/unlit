import json

from tests.modules.workflow.application.services.declared_workflows import bind, declared
from unlit.modules.workflow.application.logic.gates import verification_passed_gate
from unlit.modules.workflow.application.logic.prompt import INPUT_PRODUCERS, render_prompt
from unlit.modules.workflow.domain.phases import AgentPhase, Retry, Step
from unlit.modules.workflow.domain.results import RESULT_MODELS, ResolveResult

BUILT = declared()
INTEGRATE = BUILT.service.integrate()

RESOLVE_INPUTS = ("branch", "base_branch", "merge_tip", "conflict_files", "verification")
SUITE = ["uv run pytest"]
INTEGRATION_BRANCH = "m5-integrate"
BASE_BRANCH = "main"
MERGE_TIP = "m5/story-the-resolver-5216cbee"
CONFLICT_FILES = ["unlit/modules/workflow/application/logic/prompt.py", "docs/notes with space.md"]
GREEN = {"passed": True, "verified": [], "detail": ""}


def test_integrate_is_resolve_then_verify_with_no_worktree_phase():
    assert INTEGRATE.name == "integrate"
    assert tuple((phase.name, type(phase)) for phase in INTEGRATE.phases) == (("resolve", AgentPhase), ("verify", Step))
    assert INTEGRATE.phase_names == ("resolve", "verify")
    assert "worktree" not in INTEGRATE.phase_names


def test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts():
    phase = INTEGRATE.phase("resolve")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "resolver"
    assert phase.inputs == RESOLVE_INPUTS
    assert phase.result is ResolveResult
    assert RESULT_MODELS["ResolveResult"] is ResolveResult
    assert phase.gates == (BUILT.merge_gate.merge_completed_gate,)
    assert phase.writes is None
    assert phase.retry == Retry(2, ("gate_failed", "schema_invalid"))


def test_verify_is_shaped_exactly_like_the_task_workflows_verify():
    phase = INTEGRATE.phase("verify")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.verify.run_suite
    assert phase.gates == (verification_passed_gate,)
    assert dict(phase.args) == {}
    assert phase.best_effort is False
    assert phase.when is None
    assert phase.skip_to is None
    assert phase == BUILT.service.task().phase("verify")


def test_no_resolve_input_is_produced_by_another_phase():
    assert INTEGRATE.phase("resolve").inputs == RESOLVE_INPUTS
    assert not set(RESOLVE_INPUTS) & set(INPUT_PRODUCERS)


def test_the_workflow_still_holds_exactly_the_gates_this_suite_covers():
    assert [(phase.name, gate) for phase in INTEGRATE.phases for gate in phase.gates] == [
        ("resolve", BUILT.merge_gate.merge_completed_gate),
        ("verify", verification_passed_gate),
    ]


def test_the_verification_gate_passes_a_green_suite_on_the_verify_phase():
    gate = INTEGRATE.phase("verify").gates[0]
    resolved = ResolveResult(resolved=True, summary="kept both stories' edits in both files").model_dump(mode="json")
    values = {"resolve": resolved, "result": GREEN, "verify": GREEN}
    assert gate(**bind(gate, values)) is None


def test_every_resolve_input_renders_through_the_shipped_table():
    context = {
        "branch": INTEGRATION_BRANCH,
        "base": BASE_BRANCH,
        "merge_tip": MERGE_TIP,
        "conflict_files": list(CONFLICT_FILES),
        "commands": list(SUITE),
    }
    rendered = render_prompt(INTEGRATE.phase("resolve"), context)
    assert rendered.inputs == RESOLVE_INPUTS
    assert rendered.text.startswith("# phase: resolve\n# role: resolver\n")
    bodies = dict(rendered.sections)
    assert bodies["branch"] == INTEGRATION_BRANCH
    assert bodies["base_branch"] == BASE_BRANCH
    assert bodies["merge_tip"] == MERGE_TIP
    assert json.loads(bodies["conflict_files"]) == CONFLICT_FILES
    assert json.loads(bodies["verification"]) == SUITE
