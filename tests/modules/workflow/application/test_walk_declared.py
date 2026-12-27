"""Use case: walk one subtask through the run's flow, on the real controller over the edge fakes, in a held run: what
the walk binds and refuses, and how a flow's walk ends."""

import pytest

from tests.fakes.scripted_agent import Acts, Answers, Garbles, Play
from tests.modules.workflow.application.services import docs_commit_answers
from tests.modules.workflow.application.task_walk import (
    CARD,
    CARD_ID,
    GATE_CONTEXT,
    GREEN,
    PLAN_HASH,
    SPEC_PATH,
    STORY,
    Crash,
    agent_rows,
    agents_after,
    briefs,
    crash,
    events_after,
    head_seq,
    headed,
    parked,
    roles,
    saved,
    seeded,
    steps_after,
    summary,
    task_git,
    tasking,
    walk,
)
from tests.modules.workflow.application.wired import BRANCH, WT, declared_workflows
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.docs_commit import SPEC_SUBJECT_TEMPLATE, plan_hash
from unlit.modules.workflow.application.logic.resume import mismatch_message
from unlit.modules.workflow.application.logic.suite_report import log_section
from unlit.modules.workflow.application.services.walk_service import NO_VERIFICATION
from unlit.modules.workflow.contract import CheckpointMismatched, WalkRefused
from unlit.modules.workflow.domain.command_result import CommandResult

_WT = str(WT)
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
IMPLEMENTED = Answers({"plan_hash": PLAN_HASH})


def triggered() -> StopSignal:
    stop = StopSignal()
    stop.trigger(STORY)
    return stop


@pytest.mark.parametrize("workflow", ["task", "repair"])
def test_the_prompt_paths_are_protected(workflow):
    checkpoint = parked(tasking(), workflow=workflow, check_commands=("chk a",),
                        protected=("architecture/", "prompts/fix.md"), task_edits=PROMPTED)

    assert seeded(checkpoint)["protected"] == ["unlit.toml", "architecture", "prompts/fix.md", ".unlit/prompts/audit.md"]


def test_a_flow_with_no_checker_binds_no_protected_paths():
    binding = seeded(parked(tasking(), task_edits={"step": OWN_PROMPTS}))

    assert ("checks" in binding, "protected" in binding) == (False, False)


@pytest.mark.parametrize("changes, protected, expected", [
    pytest.param({}, None, lambda s: s.task(), id="unchecked task"),
    pytest.param({"check_commands": ("chk a",), "protected": ("architecture/",)}, ["unlit.toml", "architecture"],
                 lambda s: s.task(2), id="checked task"),
    pytest.param({"workflow": "repair", "check_commands": ("chk a",)}, ["unlit.toml"], lambda s: s.repair(2),
                 id="repair"),
    pytest.param({"workflow": "integrate"}, None, lambda s: s.integrate(), id="integrate"),
])
def test_a_walk_with_no_flow_has_todays_binding(changes, protected, expected):
    w = tasking()

    checkpoint = parked(w, task_edits=None, **changes)

    assert seeded(checkpoint).get("protected") == protected
    assert checkpoint.checkpoint.digest == expected(declared_workflows(w)).digest()


def test_a_checked_walk_with_no_flow_binds_only_the_commands_protected_paths():
    w = tasking()

    checkpoint = parked(w, check_commands=("chk a",), protected=("architecture/",))

    binding = seeded(checkpoint)
    assert (binding["checks"], binding["protected"]) == (["chk a"], ["unlit.toml", "architecture"])
    assert checkpoint.checkpoint.digest == declared_workflows(w).task(2).digest()


def test_a_walk_with_no_flow_walks_the_bundled_task():
    assert parked(tasking(), task_edits=None).checkpoint.digest == (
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
    w = tasking()

    assert parked(w, **changes).checkpoint.digest == expected(declared_workflows(w)).digest()


def test_a_flow_that_no_longer_resolves_is_refused_with_nothing_recorded():
    w = tasking()

    task, _ = walk(w, task_edits=NOT_A_FLOW)
    repair, _ = walk(w, workflow="repair", check_commands=("chk",), task_edits=NOT_A_FLOW)

    assert (task, repair) == (WalkRefused(None, REFUSED), WalkRefused(None, REFUSED))
    assert (w.fakes.git.calls, w.agent.launches, events_after(w, 0)) == ([], [], [])


def test_repair_with_no_checker_is_refused_before_the_flow_is_read():
    answer, _ = walk(tasking(), workflow="repair", task_edits=NOT_A_FLOW)

    assert answer == WalkRefused(None, "the repair workflow needs a checker, and the walk was given none")


@pytest.mark.parametrize("saved_under, resumed_with", [
    pytest.param(QUICK, UNVERIFIED, id="another flow"),
    pytest.param(QUICK, None, id="no flow"),
    pytest.param(None, QUICK, id="a flow over no flow"),
])
def test_a_resume_under_another_flow_is_a_checkpoint_mismatch(saved_under, resumed_with):
    w = tasking()
    parked_under = parked(w, task_edits=saved_under)
    mark = head_seq(w)

    answer, _ = walk(w, resume_from=parked_under, task_edits=resumed_with)

    expected = declared_workflows(w).task(None, resumed_with).digest()
    assert answer == CheckpointMismatched(mismatch_message(parked_under, "task", expected))
    assert (w.fakes.git.calls, w.agent.launches, events_after(w, mark)) == ([], [], [])


def test_a_resume_under_the_same_flow_is_kept():
    w = tasking(plays={"implement": [Acts(crash, IMPLEMENTED), IMPLEMENTED]})
    headed(w)
    with pytest.raises(Crash):
        walk(w, task_edits=QUICK)
    killed = saved(w)

    answer, _ = walk(w, resume_from=killed, task_edits=QUICK)

    assert (summary(answer).status, summary(answer).resumed_at) == ("done", "implement")


@pytest.mark.parametrize("changes", [
    pytest.param({"task_edits": QUICK}, id="a flow with verify"),
    pytest.param({"task_edits": None}, id="no flow"),
    pytest.param({"workflow": "repair", "check_commands": ("chk",), "task_edits": UNVERIFIED}, id="repair"),
    pytest.param({"workflow": "integrate", "task_edits": UNVERIFIED}, id="integrate"),
])
def test_the_no_verification_warning_is_never_for_repair_or_with_verify(changes):
    answer, _ = walk(tasking(), stop=triggered(), **changes)

    assert (summary(answer).status, summary(answer).warnings) == ("stopped", [])


FEEDBACK = "the diff logs the API token; remove it"
SPEC_HASH = plan_hash(f"The scripted spec at {SPEC_PATH}.\n".encode("utf-8"))
"""The hash of the spec the scripted `spec_author` writes at `SPEC_PATH`."""
GUARDED = {**QUICK, "step": {"audit": {"prompt": AUDIT_PROMPT, "blocks": True, "on_fail": "implement",
                                       "after": "implement"}}}
ADVISORY = {**QUICK, "step": {"audit": {"prompt": AUDIT_PROMPT, "blocks": False, "after": "implement"}}}
LINTED = {**QUICK, "step": {"lint": {"run": ["lint-x --all"], "after": "implement"}}}
ADVISORY_LINT = {**QUICK, "step": {"lint": {"run": ["lint-x --all"], "blocks": False, "after": "implement"}}}
QUICK_STEPS = ["worktree", "mark_in_progress", "verify", "mark_done"]


def failing(feedback: str) -> Answers:
    """An own agent step's failing answer."""
    return Answers({"ok": False, "feedback": feedback})


def broke() -> None:
    raise RuntimeError("the harness broke")


def test_the_quick_flow_walks_to_done():
    w = tasking()

    result, _ = walk(w, task_edits=QUICK)

    assert (summary(result).status, summary(result).warnings) == ("done", [])
    assert steps_after(w, 0) == QUICK_STEPS
    assert roles(w) == ["explorer", "coder", "reviewer"]
    assert [phase for phase in agents_after(w, 0) if "done" in agent_rows(w, phase)] == ["explore", "implement", "review"]


def test_a_blocking_step_sends_its_feedback_back_and_then_passes():
    w = tasking(plays={"audit": [failing(FEEDBACK), Answers({"ok": True})]})

    result, _ = walk(w, task_edits=GUARDED)

    implement = briefs(w, "implement")
    assert summary(result).status == "done"
    assert roles(w) == ["explorer", "coder", "audit", "coder", "audit", "reviewer"]
    assert (len(implement), FEEDBACK in implement[0], FEEDBACK in implement[1]) == (2, False, True)


def test_a_blocking_step_out_of_loops_escalates_with_its_feedback():
    w = tasking(plays={"audit": [failing(FEEDBACK)]})

    result, _ = walk(w, task_edits=GUARDED)

    found = summary(result)
    assert (found.status, found.failed_phase) == ("escalated", "audit")
    assert FEEDBACK in found.detail
    assert roles(w) == ["explorer", "coder", "audit", "coder", "audit"]


LINT_EXITS_1: list = [(["lint-x"], CommandResult(1, "", "lint says no\n")), (["uv"], GREEN)]
LINT_CANNOT_START: list = [(["lint-x"], FileNotFoundError(2, "No such file or directory", "lint-x")), (["uv"], GREEN)]


@pytest.mark.parametrize("edits, plays, commands, warned", [
    pytest.param(ADVISORY, {"audit": [failing("advice only")]}, None, None, id="ok_false"),
    pytest.param(ADVISORY, {"audit": [Garbles("not json")]}, None, "advisory step 'audit' failed: ", id="bad_answer"),
    pytest.param(ADVISORY, {"audit": [Acts(broke)]}, None,
                 "advisory step 'audit' failed: RuntimeError: the harness broke", id="harness_error"),
    pytest.param(ADVISORY_LINT, {}, LINT_EXITS_1, None, id="command_exits_1"),
    pytest.param(ADVISORY_LINT, {}, LINT_CANNOT_START, "best-effort phase 'lint' failed: VerifyError: could not run",
                 id="command_cannot_start"),
])
def test_an_advisory_step_that_fails_every_way_lets_the_walk_go_on(edits, plays: dict[str, list[Play]], commands,
                                                                    warned):
    w = tasking(plays=plays, **({} if commands is None else {"commands": commands}))

    result, _ = walk(w, task_edits=edits)

    found = summary(result)
    assert (found.status, found.failed_phase) == ("done", None)
    assert roles(w).count("reviewer") == 1
    if warned is None:
        assert found.warnings == []
    else:
        assert len(found.warnings) == 1
        assert found.warnings[0].startswith(warned)


def test_a_command_step_runs_in_the_worktree_and_logs():
    w = tasking(commands=[(["lint-x"], CommandResult(0, "All good\n", "")), (["uv"], GREEN)])

    result, run = walk(w, task_edits=LINTED)

    log = run.folder / CARD_ID / "lint.1" / "stdout.log"
    assert summary(result).status == "done"
    assert steps_after(w, 0) == ["worktree", "mark_in_progress", "lint", "verify", "mark_done"]
    assert [(argv, cwd) for argv, cwd, _ in w.fakes.commands.calls] == [
        (["lint-x", "--all"], _WT), (["uv", "run", "pytest", "-q"], _WT)]
    assert log.read_text(encoding="utf-8") == log_section("lint-x --all", 0, "All good\n")


def test_a_spec_without_a_plan_is_committed_and_the_review_counts_its_tags():
    committed = docs_commit_answers.commit_one(SPEC_PATH, SPEC_HASH, SPEC_SUBJECT_TEMPLATE.format(title=CARD.title),
                                               _WT)
    git = {
        **task_git(),
        docs_commit_answers.listed(_WT): f"{SPEC_PATH}\n",
        docs_commit_answers.add_one(SPEC_PATH, _WT): "",
        docs_commit_answers.staged_one(SPEC_PATH, _WT): f"{SPEC_PATH}\n",
        committed: "",
    }
    w = tasking(git=git, plays={"review": [Answers({"commit_count": 1, "tagged_count": 1, "plan_hash": SPEC_HASH})]})

    result, _ = walk(w, task_edits={"steps": ["explore", "spec", "implement", "review"]})

    assert (summary(result).status, summary(result).warnings) == ("done", [])
    assert steps_after(w, 0) == ["worktree", "mark_in_progress", "docs_commit", "verify", "mark_done"]
    assert roles(w) == ["explorer", "spec_author", "coder", "reviewer"]
    assert list(committed) in w.fakes.git.calls


BLOCKED_CODER = Answers({"blocked": True, "blocked_reason": "the baseline suite was already red", "plan_hash": PLAN_HASH})


@pytest.mark.parametrize("plays, status", [
    pytest.param({}, "done", id="done"),
    pytest.param({"implement": [BLOCKED_CODER]}, "escalated", id="escalated"),
])
def test_a_flow_without_verify_warns_once_per_subtask(plays, status):
    w = tasking(plays=plays)

    flowed, _ = walk(w, task_edits=UNVERIFIED)
    plain, _ = walk(w, run_id="run-2")

    warning = NO_VERIFICATION.format(branch=BRANCH)
    warnings = summary(flowed).warnings
    assert summary(flowed).status == status
    assert (warnings.count(warning), warnings[-1]) == (1, warning)
    assert not any(each.startswith("no verification") for each in summary(plain).warnings)


def test_a_suiteless_flow_without_explore_stops_at_worktree():
    w = tasking()

    result, _ = walk(w, task_edits={"remove": ["explore"]}, commands=(), extra_context={**GATE_CONTEXT, "suite_cmds": []})

    assert (summary(result).status, summary(result).failed_phase) == ("escalated", "worktree")
    assert steps_after(w, 0) == ["worktree"]
    assert roles(w) == []


def test_two_flows_walk_apart_in_one_process():
    first_flow = {**QUICK, "step": {"lint_a": {"run": ["lint-a"], "after": "implement"}}}
    second_flow = {**QUICK, "step": {"lint_b": {"run": ["lint-b"], "after": "implement"}}}
    w = tasking(commands=[(["lint-a"], CommandResult(0, "", "")), (["lint-b"], CommandResult(0, "", "")),
                          (["uv"], GREEN)])

    first, _ = walk(w, task_edits=first_flow)
    second, _ = walk(w, run_id="run-2", task_edits=second_flow)

    assert (summary(first).status, summary(second).status) == ("done", "done")
    assert steps_after(w, 0) + steps_after(w, 0, "run-2") == [
        "worktree", "mark_in_progress", "lint_a", "verify", "mark_done",
        "worktree", "mark_in_progress", "lint_b", "verify", "mark_done",
    ]
    assert [argv for argv, _, _ in w.fakes.commands.calls if argv[0].startswith("lint")] == [["lint-a"], ["lint-b"]]
