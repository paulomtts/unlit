"""Integration: walking one subtask through the run's flow, through the controller; over the fakes for what the walk
binds and refuses, and over the real engine for how a flow's walk ends."""

import pytest

from tests.modules.workflow.application.helpers import SAVED_NAME, a_command, a_saved, walk_parts
from tests.modules.workflow.application.services.declared_workflows import declared
from unlit.modules.workflow.application.logic.resume import mismatch_message
from unlit.modules.workflow.contract import CheckpointMismatched, SubtaskWalked, WalkRefused
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary

QUICK = {"remove": ["spec", "validate_spec", "plan", "validate_plan"]}
AUDIT_PROMPT = {"path": ".unlit/prompts/audit.md", "text": "Audit the diff."}
FIX_PROMPT = {"path": "prompts/fix.md/", "text": "Fix what the check found."}
OWN_PROMPTS = {
    "audit": {"prompt": AUDIT_PROMPT, "after": "review"},
    "implement": {"prompt": {"path": ".unlit/prompts/audit.md", "text": "Write the code."}},
}
PROMPTED = {"step": {**OWN_PROMPTS, "fix": {"prompt": FIX_PROMPT}}}
"""A flow for a checked walk: its `fix` table is refused when the walk has no checker."""
UNVERIFIED = {**QUICK, "verify": False}
NOT_A_FLOW = {"steps": ["validate_plan"]}
REFUSED = "the run's recorded flow no longer resolves: steps[0]: 'validate_plan' needs the step 'plan' before it"


def first_plan(**changes):
    walk = walk_parts()
    walk.controller.walk_subtask(a_command(**changes))
    return walk.engine.plans[0]


@pytest.mark.parametrize("workflow", ["task", "repair"])
def test_the_prompt_paths_are_protected(workflow):
    plan = first_plan(workflow=workflow, check_commands=("chk a",), protected=("architecture/", "prompts/fix.md"),
                      task_edits=PROMPTED)

    assert plan.binding["protected"] == ["unlit.toml", "architecture", "prompts/fix.md", ".unlit/prompts/audit.md"]


def test_a_flow_with_no_checker_binds_no_protected_paths():
    plan = first_plan(task_edits={"step": OWN_PROMPTS})

    assert ("checks" in plan.binding, "protected" in plan.binding) == (False, False)


@pytest.mark.parametrize("changes", [
    pytest.param({}, id="unchecked task"),
    pytest.param({"check_commands": ("chk a",), "protected": ("architecture/",)}, id="checked task"),
    pytest.param({"workflow": "repair", "check_commands": ("chk a",)}, id="repair"),
    pytest.param({"workflow": "integrate"}, id="integrate"),
])
def test_a_walk_with_no_flow_has_todays_binding(changes):
    """The two calls differ only in naming the field; the exact values are pinned beside it, in the two tests below."""
    today = first_plan(**changes)
    unflowed = first_plan(task_edits=None, **changes)

    assert dict(unflowed.binding) == dict(today.binding)
    assert unflowed.deps.workflow.phase_names == today.deps.workflow.phase_names
    assert unflowed.deps.workflow.digest() == today.deps.workflow.digest()


def test_a_checked_walk_with_no_flow_binds_only_the_commands_protected_paths():
    plan = first_plan(check_commands=("chk a",), protected=("architecture/",))

    assert (plan.binding["checks"], plan.binding["protected"]) == (["chk a"], ["unlit.toml", "architecture"])
    assert plan.deps.workflow.digest() == declared().service.task(2).digest()


def test_a_walk_with_no_flow_walks_the_bundled_task():
    assert first_plan(task_edits=None).deps.workflow.digest() == (
        "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62")


@pytest.mark.parametrize("changes, expected", [
    pytest.param({"task_edits": QUICK}, lambda s: s.task(None, QUICK), id="task"),
    pytest.param({"task_edits": QUICK, "check_commands": ("chk a",)}, lambda s: s.task(2, QUICK), id="checked task"),
    pytest.param({"workflow": "repair", "check_commands": ("chk a",), "max_fixes": 1,
                  "task_edits": {"step": {"fix": {"model": "opus"}}}},
                 lambda s: s.repair(1, {"step": {"fix": {"model": "opus"}}}), id="repair"),
    pytest.param({"workflow": "integrate", "task_edits": NOT_A_FLOW}, lambda s: s.integrate(),
                 id="integrate ignores the flow"),
])
def test_the_walk_runs_the_workflow_the_flow_composes(changes, expected):
    assert first_plan(**changes).deps.workflow.digest() == expected(declared().service).digest()


def test_a_flow_that_no_longer_resolves_is_refused_with_nothing_recorded():
    walk = walk_parts()

    task = walk.controller.walk_subtask(a_command(task_edits=NOT_A_FLOW))
    repair = walk.controller.walk_subtask(a_command(workflow="repair", check_commands=("chk",), task_edits=NOT_A_FLOW))

    assert (task, repair) == (WalkRefused(None, REFUSED), WalkRefused(None, REFUSED))
    assert (walk.engine.plans, walk.git.calls, walk.built) == ([], [], [])


def test_repair_with_no_checker_is_refused_before_the_flow_is_read():
    walk = walk_parts()

    answer = walk.controller.walk_subtask(a_command(workflow="repair", task_edits=NOT_A_FLOW))

    assert answer == WalkRefused(None, "the repair workflow needs a checker, and the walk was given none")


@pytest.mark.parametrize("saved_under, resumed_with", [
    pytest.param(QUICK, UNVERIFIED, id="another flow"),
    pytest.param(QUICK, None, id="no flow"),
    pytest.param(None, QUICK, id="a flow over no flow"),
])
def test_a_resume_under_another_flow_is_a_checkpoint_mismatch(saved_under, resumed_with):
    service = declared().service
    saved = a_saved(digest=service.task(None, saved_under).digest())
    walk = walk_parts()

    answer = walk.controller.walk_subtask(a_command(resume_from=saved, task_edits=resumed_with))

    expected = service.task(None, resumed_with).digest()
    assert answer == CheckpointMismatched(mismatch_message(saved, "task", expected))
    assert (walk.engine.plans, walk.git.calls) == ([], [])


def test_a_resume_under_the_same_flow_is_kept():
    agent = {"name": SAVED_NAME, "current_turn": None, "queue": [{"kwargs": {"phase": "implement", "loop": 0}}]}
    saved = a_saved(agent=agent, digest=declared().service.task(None, QUICK).digest())
    walk = walk_parts()

    answer = walk.controller.walk_subtask(a_command(resume_from=saved, task_edits=QUICK))

    assert isinstance(answer, SubtaskWalked)
    assert answer.summary.resumed_at == "implement"


@pytest.mark.parametrize("changes", [
    pytest.param({"task_edits": QUICK}, id="a flow with verify"),
    pytest.param({"task_edits": None}, id="no flow"),
    pytest.param({"workflow": "repair", "check_commands": ("chk",), "task_edits": UNVERIFIED}, id="repair"),
    pytest.param({"workflow": "integrate", "task_edits": UNVERIFIED}, id="integrate"),
])
def test_the_no_verification_warning_is_never_for_repair_or_with_verify(changes):
    answer = walk_parts().controller.walk_subtask(a_command(**changes))

    assert answer == SubtaskWalked(SubtaskSummary(warnings=[]))
