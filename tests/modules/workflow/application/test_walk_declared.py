"""Integration: walking one subtask through the run's flow, through the controller; over the fakes for what the walk
binds and refuses, and over the real engine for how a flow's walk ends."""

import pytest

from tests.modules.workflow.application.helpers import SAVED_NAME, a_command, a_saved, walk_parts
from tests.modules.workflow.application.services import docs_commit_answers
from tests.modules.workflow.application.services.declared_workflows import declared
from tests.modules.workflow.application.services.worktree_answers import BRANCH
from tests.modules.workflow.walk_rig import (
    CARD,
    CARD_ID,
    GATE_CONTEXT,
    OTHER_RUN,
    RUN,
    SPEC_BODY,
    SPEC_PATH,
    WT,
    Faults,
    Journals,
    Rig,
    Walked,
    implemented,
)
from unlit.modules.workflow.application.logic.docs_commit import SPEC_SUBJECT_TEMPLATE, plan_hash
from unlit.modules.workflow.application.logic.resume import mismatch_message
from unlit.modules.workflow.application.logic.suite_report import log_section
from unlit.modules.workflow.application.services.walk_service import NO_VERIFICATION
from unlit.modules.workflow.contract import CheckpointMismatched, SubtaskWalked, WalkRefused
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.results import ReviewResult, StepResult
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


FEEDBACK = "the diff logs the API token; remove it"
SPEC_HASH = plan_hash(SPEC_BODY.encode("utf-8"))
GUARDED = {**QUICK, "step": {"audit": {"prompt": AUDIT_PROMPT, "blocks": True, "on_fail": "implement",
                                       "after": "implement"}}}
ADVISORY = {**QUICK, "step": {"audit": {"prompt": AUDIT_PROMPT, "blocks": False, "after": "implement"}}}
LINTED = {**QUICK, "step": {"lint": {"run": ["lint-x --all"], "after": "implement"}}}
ADVISORY_LINT = {**QUICK, "step": {"lint": {"run": ["lint-x --all"], "blocks": False, "after": "implement"}}}
QUICK_STEPS = ["worktree", "mark_in_progress", "verify", "mark_done"]


def answered(ok: bool, feedback: str = "") -> str:
    """An own agent step's answer."""
    return StepResult(ok=ok, feedback=feedback).model_dump_json()


def briefs(rig: Rig, phase: str) -> list[str]:
    """Every brief the phase `phase` dispatched, in order."""
    return [text for _, text in rig.dispatch_files.writes if f"# phase: {phase}\n" in text]


def test_the_quick_flow_walks_to_done():
    rig = Rig()

    walked = rig.walk(task_edits=QUICK)

    assert (walked.summary.status, walked.summary.warnings) == ("done", [])
    assert walked.step_names() == QUICK_STEPS
    assert rig.launcher.launched() == ["explorer", "coder", "reviewer"]
    assert [name for name, status in walked.agent_phases if status == "done"] == ["explore", "implement", "review"]


def test_a_blocking_step_sends_its_feedback_back_and_then_passes():
    rig = Rig(results={"audit": [answered(False, FEEDBACK), answered(True)]})

    walked = rig.walk(task_edits=GUARDED)

    implement = briefs(rig, "implement")
    assert walked.summary.status == "done"
    assert rig.launcher.launched() == ["explorer", "coder", "audit", "coder", "audit", "reviewer"]
    assert (len(implement), FEEDBACK in implement[0], FEEDBACK in implement[1]) == (2, False, True)


def test_a_blocking_step_out_of_loops_escalates_with_its_feedback():
    rig = Rig(results={"audit": [answered(False, FEEDBACK)]})

    walked = rig.walk(task_edits=GUARDED)

    assert (walked.summary.status, walked.summary.failed_phase) == ("escalated", "audit")
    assert FEEDBACK in walked.summary.detail
    assert rig.launcher.launched() == ["explorer", "coder", "audit", "coder", "audit"]


@pytest.mark.parametrize("edits, rig_changes, warned", [
    pytest.param(ADVISORY, {"results": {"audit": [answered(False, "advice only")]}}, None, id="ok_false"),
    pytest.param(ADVISORY, {"results": {"audit": ["not json"]}}, "advisory step 'audit' failed: ", id="bad_answer"),
    pytest.param(ADVISORY, {"ends": {"audit": [RuntimeError("the harness broke")]}},
                 "advisory step 'audit' failed: RuntimeError: the harness broke", id="harness_error"),
    pytest.param(ADVISORY_LINT, {"answers": [(["lint-x"], CommandResult(1, "", "lint says no\n"))],
                                 "step_phases": ["lint"]}, None, id="command_exits_1"),
    pytest.param(ADVISORY_LINT, {"answers": [(["lint-x"], FileNotFoundError(2, "No such file or directory", "lint-x"))],
                                 "step_phases": ["lint"]}, "best-effort phase 'lint' failed: VerifyError: could not run",
                 id="command_cannot_start"),
])
def test_an_advisory_step_that_fails_every_way_lets_the_walk_go_on(edits, rig_changes, warned):
    rig = Rig(**rig_changes)

    walked = rig.walk(task_edits=edits)

    assert (walked.summary.status, walked.summary.failed_phase) == ("done", None)
    assert rig.launcher.count("reviewer") == 1
    if warned is None:
        assert walked.summary.warnings == []
    else:
        assert len(walked.summary.warnings) == 1
        assert walked.summary.warnings[0].startswith(warned)


def test_a_command_step_runs_in_the_worktree_and_logs():
    rig = Rig(answers=[(["lint-x"], CommandResult(0, "All good\n", ""))], step_phases=["lint"])

    walked = rig.walk(task_edits=LINTED)

    log = RUN.folder / CARD_ID / "lint.1" / "stdout.log"
    assert walked.summary.status == "done"
    assert walked.step_names() == ["worktree", "mark_in_progress", "lint", "verify", "mark_done"]
    assert [(argv, cwd) for argv, cwd, _ in rig.runner.calls] == [
        (["lint-x", "--all"], WT), (["uv", "run", "pytest", "-q"], WT)]
    assert rig.logs.files[log] == log_section("lint-x --all", 0, "All good\n")


def test_a_spec_without_a_plan_is_committed_and_the_review_counts_its_tags():
    committed = docs_commit_answers.commit_one(SPEC_PATH, SPEC_HASH, SPEC_SUBJECT_TEMPLATE.format(title=CARD.title), WT)
    git = {
        docs_commit_answers.add_one(SPEC_PATH, WT): "",
        docs_commit_answers.staged_one(SPEC_PATH, WT): f"{SPEC_PATH}\n",
        committed: "",
    }
    review = ReviewResult(findings=[], unresolved_blockers=[], fix_summary="nothing needed fixing", porcelain="",
                          commit_count=1, tagged_count=1, plan_hash=SPEC_HASH).model_dump_json()
    rig = Rig(git=git, results={"reviewer": [review]})

    walked = rig.walk(task_edits={"steps": ["explore", "spec", "implement", "review"]})

    assert (walked.summary.status, walked.summary.warnings) == ("done", [])
    assert walked.step_names() == ["worktree", "mark_in_progress", "docs_commit", "verify", "mark_done"]
    assert rig.launcher.launched() == ["explorer", "spec_author", "coder", "reviewer"]
    assert list(committed) in rig.git.calls


@pytest.mark.parametrize("rig_changes, status", [
    pytest.param({}, "done", id="done"),
    pytest.param({"results": {"coder": [implemented(blocked=True)]}}, "escalated", id="escalated"),
])
def test_a_flow_without_verify_warns_once_per_subtask(rig_changes, status):
    flowed = Rig(**rig_changes)
    unflowed = Rig(**rig_changes)

    walked = flowed.walk(task_edits=UNVERIFIED)
    plain = unflowed.walk()

    warning = NO_VERIFICATION.format(branch=BRANCH)
    assert walked.summary.status == status
    assert walked.summary.warnings.count(warning) == 1
    assert walked.summary.warnings[-1] == warning
    assert not any(each.startswith("no verification") for each in plain.summary.warnings)


def test_a_suiteless_flow_without_explore_stops_at_worktree():
    rig = Rig()

    walked = rig.walk(task_edits={"remove": ["explore"]}, commands=(),
                      extra_context={**GATE_CONTEXT, "suite_cmds": []})

    assert (walked.summary.status, walked.summary.failed_phase) == ("escalated", "worktree")
    assert walked.step_names() == ["worktree"]
    assert rig.launcher.launched() == []


def test_two_flows_walk_apart_in_one_process():
    first_flow = {**QUICK, "step": {"lint_a": {"run": ["lint-a"], "after": "implement"}}}
    second_flow = {**QUICK, "step": {"lint_b": {"run": ["lint-b"], "after": "implement"}}}
    rig = Rig(answers=[(["lint-a"], CommandResult(0, "", "")), (["lint-b"], CommandResult(0, "", ""))],
              step_phases=["lint_a", "lint_b"])
    walked = Walked(RUN)
    controller = rig.controller(Journals(walked, Faults()))

    first = controller.walk_subtask(rig.command(RUN, task_edits=first_flow))
    second = controller.walk_subtask(rig.command(OTHER_RUN, task_edits=second_flow))

    assert (first.summary.status, second.summary.status) == ("done", "done")
    assert walked.step_names() == [
        "worktree", "mark_in_progress", "lint_a", "verify", "mark_done",
        "worktree", "mark_in_progress", "lint_b", "verify", "mark_done",
    ]
    assert [argv for argv, _, _ in rig.runner.calls if argv[0].startswith("lint")] == [["lint-a"], ["lint-b"]]
