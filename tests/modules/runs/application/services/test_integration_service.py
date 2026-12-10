from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import CLEAN_CHECK, FakeWorkflowSteps
from tests.modules.runs.application.wired import VERIFIED_PROFILE, CardSeed, a_repository, wired
from tests.modules.runs.builders import a_card_uuid, a_run, a_story_plan, a_subtask_plan, a_subtask_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.contract import RunCard, RunReported, RunSettled, SettleRun, StartRun
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    SubtaskWalkError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.integration import IntegrateEscalation, IntegrateSuccess
from unlit.modules.runs.domain.models import CheckConfig, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge, WalkEnd

REPO = Path("/w/repo")
BRANCH = "m7-integrate"
WT = Path("/w/repo/.claude/worktrees/m7-integrate")
SUITE = ("uv run pytest",)
A_ID, B_ID, C_ID, E_ID = (a_card_uuid(hex8) for hex8 in ("0000000a", "0000000b", "0000000c", "0000000e"))
TIP_A = "m7/task-task-aaaa0001-aaaa0001"
TIP_B = "m7/task-task-bbbb0001-bbbb0001"
TIP_C = "m7/task-task-cccc0001-cccc0001"


def a_task(hex8: str) -> SubtaskPlan:
    return a_subtask_plan(a_card_uuid(hex8), title=f"task {hex8}")


A = a_story_plan(A_ID, subtasks=[a_task("aaaa0001")])
B = a_story_plan(B_ID, [A_ID], subtasks=[a_task("bbbb0001")])
B_FREE = a_story_plan(B_ID, subtasks=[a_task("bbbb0001")])
C = a_story_plan(C_ID, subtasks=[a_task("cccc0001")])
EMPTY = a_story_plan(E_ID, subtasks=[])
CENSUS = (B, C, EMPTY, A)
PAIR = (B, A)
ORDER = (C_ID, A_ID, B_ID)
CLEAN = TipMerge(conflict=False, already_merged=False, files=())
HELD = TipMerge(conflict=False, already_merged=True, files=())
CONFLICT = TipMerge(conflict=True, already_merged=False, files=("src/app.py", "README.md"))
CONFLICT_C = TipMerge(conflict=True, already_merged=False, files=("docs/c.md",))
DONE = WalkEnd("done")
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
FAILED = f"the integrated branch failed its final verification in {WT}: {RED}"
MISSING = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask — Ship would run"
    " zero commands and still report success. The caller passed an empty verification.fullSuite; the orchestrator"
    " discovers these from origin/<baseBranch>, so check that the base branch actually documents its test commands."
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed"
    " unverified on purpose."
)
UNFINISHED = (
    f"a merge is already in progress in {WT}: an earlier conflict was never resolved. A human must finish it "
    f"-- resolve the conflict and commit in {WT} -- then relaunch."
)
NO_TIP = f"git merge --no-edit {TIP_A} exited 1: merge: {TIP_A} - not something we can merge"
LEFT = f"The branch and worktree are left as they are in {WT}; a human must finish the merge there, then relaunch."
GAVE_UP = (
    f"the resolver did not finish merging {TIP_B} into m7-integrate: phase 'resolve' ended escalated (MERGE_HEAD exists)."
    f" {LEFT}"
)
PARKED = (
    f"the resolver did not finish merging {TIP_B} into m7-integrate: phase 'verify' ended stopped (stopped before verify)."
    f" {LEFT}"
)
CHECKS = CheckConfig(commands=["checker"])
REPORT = {
    "clean": False, "count": 1, "findings": [{"file": "src/app.py", "line": 3, "message": "unused import"}], "detail": "",
    "protected": {},
}
FINDINGS = CheckVerdict("findings", REPORT)
CHECK_LEFT = (
    f"The branch and worktree are left as they are in {WT}; a human must fix what the check reports there and commit the"
    " fix, then resume the run."
)
NOT_CLEARED = (
    f"the fixer did not clear the check of m7-integrate: phase 'recheck' ended escalated (1 finding(s) from the check)."
    f" {CHECK_LEFT}"
)
FIX_STOPPED = f"the fixer did not clear the check of m7-integrate: phase 'fix' ended stopped (stopped before fix). {CHECK_LEFT}"


@dataclass(frozen=True)
class Given:
    """The fakes' scripts: the tips that do not exist, each tip's merge, the walker's ends in order, the suite's
    verdict, the check's verdict and the repair walks' ends in order."""

    merges: Mapping[str, TipMerge | Exception] = field(default_factory=lambda: {TIP_A: CLEAN, TIP_B: CLEAN, TIP_C: CLEAN})
    ends: Sequence[WalkEnd | Exception] = ()
    verdict: SuiteVerdict | Exception = SuiteVerdict("verified")
    missing: tuple[str, ...] = ()
    checked: CheckVerdict | Exception = CLEAN_CHECK
    repairs: Sequence[WalkEnd | Exception] = ()


def when(**changes: object) -> dict[str, object]:
    """The arguments of `integrate`: `CENSUS` in `REPO` on `main` under prefix `m7`, `SUITE` as a list, no opt-out;
    `changes` applied."""
    arguments: dict[str, object] = {
        "stories": CENSUS, "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m7", "commands": list(SUITE),
        "allow_no_verification": False,
    }
    return arguments | changes


def story(status: str = "started") -> tuple:
    return ("record_story", StoryRun(card_id="integrate", title="Integrate", level=0, status=status, tip_branch=BRANCH))


def subtask(story_id: str) -> SubtaskRun:
    return SubtaskRun(card_id=story_id, branch=BRANCH, base_branch="main", status="started", worktree_path=WT)


def recorded(story_id: str) -> tuple:
    return ("record_subtask", "integrate", subtask(story_id))


def exists(*tips: str) -> list[tuple]:
    return [("ref_exists", REPO, tip) for tip in tips]


def merge(tip: str) -> tuple:
    return ("merge_tip", REPO, WT, BRANCH, "main", tip)


def verify(commands: tuple[str, ...] = SUITE, allow: bool = False) -> tuple:
    return ("verify_suite", WT, commands, allow)


def walk(story_id: str, tip: str, files: Sequence[str]) -> tuple:
    context = {
        "merge_tip": tip, "conflict_files": list(files), "suite_cmds": list(SUITE), "allow_no_verification": False,
        "caller_provided": False, "provided_verification": None,
    }
    return ("walk_integrate", "integrate", subtask(story_id), REPO, SUITE, context, None, None)


def raised(error: type[Exception], message: str) -> tuple:
    return (error.__name__, message)


def check() -> tuple:
    return ("check", WT, CHECKS)


def check_subtask_row() -> SubtaskRun:
    return SubtaskRun(card_id="check", branch=BRANCH, base_branch="main", status="started", worktree_path=WT)


def recorded_check() -> tuple:
    return ("record_subtask", "integrate", check_subtask_row())


def repair(commands: tuple[str, ...] = SUITE, allow: bool = False) -> tuple:
    context = {
        "check": REPORT, "suite_cmds": list(commands), "allow_no_verification": allow, "caller_provided": False,
        "provided_verification": None,
    }
    return ("walk_repair", "integrate", check_subtask_row(), REPO, commands, context, None, None)


SAVED_REPAIR = RunCheckpoint(
    run_id="20261208T090000Z-0a0b0c0d", card_id="check", seq=3, workflow="repair", digest="d-repair", reason="turn",
    agent={"queue": [{"kwargs": {"phase": "fix", "loop": 0}}]},
)
"""The checkpoint of a repair walk an earlier life of the run saved before its `fix` turn."""


def resumed_repair() -> tuple:
    context = {"suite_cmds": list(SUITE), "allow_no_verification": False, "caller_provided": False,
               "provided_verification": None}
    return ("walk_repair", "integrate", check_subtask_row(), REPO, SUITE, context, None, SAVED_REPAIR)


ALL = [*exists(TIP_C, TIP_A, TIP_B), merge(TIP_C), merge(TIP_A), merge(TIP_B)]
BOTH = [*exists(TIP_A, TIP_B), merge(TIP_A), merge(TIP_B)]
RESOLVED_B = [*BOTH, story(), recorded(B_ID), walk(B_ID, TIP_B, CONFLICT.files)]


def integrated(given: Given, arguments: dict[str, object]) -> tuple[object, list[tuple]]:
    journal: list[tuple] = []
    refs = {tip: tip not in given.missing for tip in (TIP_A, TIP_B, TIP_C)}
    steps = FakeWorkflowSteps(
        refs=refs, merges=given.merges, verdict=given.verdict, checked=given.checked, journal=journal,
    )
    walker = FakeSubtaskWalker(given.ends, journal, repairs=given.repairs)
    service = IntegrationService(steps, walker, FakeRunRecords(journal, caller_holds=True))
    try:
        outcome: object = service.integrate(**arguments)
    except (ValueError, WorkflowStepError, SubtaskWalkError, CheckpointMismatchError) as error:
        outcome = raised(type(error), str(error))
    return outcome, journal


ROWS = [
    pytest.param(Given(), when(), IntegrateSuccess(BRANCH, WT, ORDER, ()), [*ALL, verify()],
                 id="clean tips merge in level then census order and walk nothing"),
    pytest.param(Given(verdict=SuiteVerdict("failed", RED)), when(), IntegrateEscalation(None, (), FAILED), [*ALL, verify()],
                 id="a failing final verification escalates after the merges"),
    pytest.param(Given(verdict=SuiteVerdict("missing", MISSING)), when(commands=[]), IntegrateEscalation(None, (), MISSING),
                 [*ALL, verify(())], id="empty commands without the opt-out escalate after merging"),
    pytest.param(Given(), when(commands=[], allow_no_verification=True), IntegrateSuccess(BRANCH, WT, ORDER, ()),
                 [*ALL, verify((), True)], id="empty commands with the opt-out skip the final check"),
    pytest.param(Given(merges={TIP_A: HELD, TIP_B: HELD, TIP_C: HELD}), when(), IntegrateSuccess(BRANCH, WT, ORDER, ()),
                 [*ALL, verify()], id="an already integrated milestone is a no-op"),
    pytest.param(Given(merges={TIP_C: CLEAN, TIP_A: WorkflowStepError(NO_TIP)}), when(), raised(WorkflowStepError, NO_TIP),
                 [*exists(TIP_C, TIP_A, TIP_B), merge(TIP_C), merge(TIP_A)], id="a failing merge propagates the workflow's error"),
    pytest.param(Given(missing=(TIP_A, TIP_B)), when(),
                 IntegrateEscalation(A_ID, (), f"cannot integrate into m7-integrate: story tip {TIP_A}, {TIP_B} does not exist in {REPO}"),
                 exists(TIP_C, TIP_A, TIP_B), id="a missing story tip escalates before anything is merged"),
    pytest.param(Given(merges={TIP_C: UnfinishedMergeError(str(WT), UNFINISHED)}), when(),
                 IntegrateEscalation(C_ID, (), UNFINISHED), [*exists(TIP_C, TIP_A, TIP_B), merge(TIP_C)],
                 id="a merge already in progress escalates without walking"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[DONE]), when(stories=PAIR),
                 IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)), [*RESOLVED_B, verify(), story("done")],
                 id="a conflict is resolved under the integrate story"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[WalkEnd("escalated", "resolve", "MERGE_HEAD exists")]),
                 when(stories=PAIR), IntegrateEscalation(B_ID, CONFLICT.files, GAVE_UP), [*RESOLVED_B, story("escalated")],
                 id="a resolver that does not finish escalates and leaves the merge for a person"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[WalkEnd("stopped", "verify", "stopped before verify")]),
                 when(stories=PAIR), IntegrateEscalation(B_ID, CONFLICT.files, PARKED), [*RESOLVED_B, story("escalated")],
                 id="a stopped resolver walk escalates the same way"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT, TIP_C: CONFLICT_C}, ends=[DONE, DONE]),
                 when(stories=(A, B_FREE, C)), IntegrateSuccess(BRANCH, WT, (A_ID, B_ID, C_ID), (B_ID, C_ID)),
                 [*exists(TIP_A, TIP_B, TIP_C), merge(TIP_A), merge(TIP_B), story(), recorded(B_ID),
                  walk(B_ID, TIP_B, CONFLICT.files), merge(TIP_C), recorded(C_ID), walk(C_ID, TIP_C, CONFLICT_C.files),
                  verify(), story("done")],
                 id="two conflicting tips walk once each under one integrate story"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: HELD}), when(stories=PAIR), IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
                 [*BOTH, verify()], id="a relaunch after a person finished the merge succeeds without walking"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[DONE], verdict=SuiteVerdict("failed", RED)),
                 when(stories=PAIR), IntegrateEscalation(None, (), FAILED), [*RESOLVED_B, verify(), story("escalated")],
                 id="a failing final verification after a resolved conflict re-records the integrate story escalated"),
    pytest.param(Given(merges={TIP_A: CONFLICT, TIP_B: UnfinishedMergeError(str(WT), UNFINISHED)}, ends=[DONE]),
                 when(stories=PAIR), IntegrateEscalation(B_ID, (), UNFINISHED),
                 [*exists(TIP_A, TIP_B), merge(TIP_A), story(), recorded(A_ID), walk(A_ID, TIP_A, CONFLICT.files), merge(TIP_B),
                  story("escalated")],
                 id="a merge in progress after a resolved conflict re-records the integrate story escalated"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[SubtaskWalkError("a journal write gave up")]),
                 when(stories=PAIR), raised(SubtaskWalkError, "a journal write gave up"), RESOLVED_B,
                 id="a subtask walk error propagates and leaves the story started"),
    pytest.param(Given(), when(repo_dir=Path("repo")),
                 raised(ValueError, "worktree_for needs an absolute repo_dir, got PosixPath('repo')"), [],
                 id="a relative repository is refused before any port"),
    pytest.param(Given(), when(stories=(EMPTY,)), IntegrateSuccess(BRANCH, WT, (), ()), [verify()],
                 id="no story with a tip still verifies once and succeeds"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[CheckpointMismatchError("saved under another digest")]),
                 when(stories=PAIR), raised(CheckpointMismatchError, "saved under another digest"), RESOLVED_B,
                 id="a checkpoint mismatch propagates"),
    pytest.param(Given(), when(stories=iter(CENSUS)), IntegrateSuccess(BRANCH, WT, ORDER, ()), [*ALL, verify()],
                 id="a one-shot iterator of stories is read once"),
    pytest.param(Given(verdict=ValueError(f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}")),
                 when(), raised(ValueError, f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}"),
                 [*ALL, verify()], id="a refused final verification propagates after the merges"),
]


@pytest.mark.parametrize("given, when, then, journal", ROWS)
def test_integrate(given, when, then, journal):
    assert integrated(given, when) == (then, journal)


def test_a_second_integrate_on_the_same_service_records_the_integrate_story_again():
    journal: list[tuple] = []
    refs = {TIP_A: True, TIP_B: True}
    steps = FakeWorkflowSteps(refs=refs, merges={TIP_A: CLEAN, TIP_B: CONFLICT}, journal=journal)
    service = IntegrationService(steps, FakeSubtaskWalker([DONE, DONE], journal), FakeRunRecords(journal, caller_holds=True))
    first = service.integrate(**when(stories=PAIR))
    second = service.integrate(**when(stories=PAIR))
    one_pass = [*RESOLVED_B, verify(), story("done")]
    assert (first, second, journal) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)), IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)),
        [*one_pass, *one_pass],
    )


def test_without_a_checker_integrate_makes_the_calls_it_made():
    clean = integrated(Given(merges={TIP_A: CLEAN, TIP_B: CLEAN}), when(stories=PAIR))
    resolved = integrated(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[DONE]), when(stories=PAIR))

    assert (clean, resolved) == (
        (IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), [*BOTH, verify()]),
        (IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)), [*RESOLVED_B, verify(), story("done")]),
    )


def test_a_clean_check_records_nothing_and_verifies():
    assert integrated(Given(), when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), [*BOTH, check(), verify()],
    )


def test_findings_walk_the_repair_then_verify():
    given = Given(checked=FINDINGS, repairs=[DONE])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
        [*BOTH, check(), story(), recorded_check(), repair(), verify(), story("done")],
    )


@pytest.mark.parametrize("end, detail", [
    pytest.param(WalkEnd("escalated", "recheck", "1 finding(s) from the check"), NOT_CLEARED, id="the fixer gave up"),
    pytest.param(WalkEnd("stopped", "fix", "stopped before fix"), FIX_STOPPED, id="the repair walk was stopped"),
])
def test_a_repair_that_does_not_finish_escalates_naming_no_story(end, detail):
    given = Given(checked=FINDINGS, repairs=[end])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), detail),
        [*BOTH, check(), story(), recorded_check(), repair(), story("escalated")],
    )


def test_a_broken_checker_escalates():
    given = Given(checked=CheckVerdict("broken", None, "checker: command not found"))

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), f"the check of the integrated branch could not run in {WT}: checker: command not found"),
        [*BOTH, check()],
    )


def test_the_check_runs_after_the_last_merge_and_before_the_verification():
    assert integrated(Given(), when(checks=CHECKS)) == (IntegrateSuccess(BRANCH, WT, ORDER, ()), [*ALL, check(), verify()])


@pytest.mark.parametrize("given, arguments, then, journal", [
    pytest.param(Given(missing=(TIP_A,)), when(checks=CHECKS),
                 IntegrateEscalation(A_ID, (), f"cannot integrate into m7-integrate: story tip {TIP_A} does not exist in {REPO}"),
                 exists(TIP_C, TIP_A, TIP_B), id="a missing tip"),
    pytest.param(Given(merges={TIP_C: UnfinishedMergeError(str(WT), UNFINISHED)}), when(checks=CHECKS),
                 IntegrateEscalation(C_ID, (), UNFINISHED), [*exists(TIP_C, TIP_A, TIP_B), merge(TIP_C)],
                 id="an unfinished merge"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[WalkEnd("escalated", "resolve", "MERGE_HEAD exists")]),
                 when(stories=PAIR, checks=CHECKS), IntegrateEscalation(B_ID, CONFLICT.files, GAVE_UP),
                 [*RESOLVED_B, story("escalated")], id="a resolver that did not finish"),
])
def test_an_escalation_before_the_merges_end_makes_no_check(given, arguments, then, journal):
    assert integrated(given, arguments) == (then, journal)


def test_a_repair_after_a_conflict_records_the_integrate_story_once():
    given = Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[DONE], checked=FINDINGS, repairs=[DONE])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)),
        [*RESOLVED_B, check(), recorded_check(), repair(), verify(), story("done")],
    )


def test_a_refused_check_propagates_before_anything_is_walked_or_verified():
    refusal = f"check needs an existing absolute worktree directory, got {WT!r}"

    assert integrated(Given(checked=ValueError(refusal)), when(stories=PAIR, checks=CHECKS)) == (
        raised(ValueError, refusal), [*BOTH, check()],
    )


def test_a_failing_verification_after_a_done_repair_re_records_the_story_escalated():
    given = Given(checked=FINDINGS, repairs=[DONE], verdict=SuiteVerdict("failed", RED))

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), FAILED),
        [*BOTH, check(), story(), recorded_check(), repair(), verify(), story("escalated")],
    )


def test_the_repair_is_given_the_callers_suite_and_opt_out():
    given = Given(checked=FINDINGS, repairs=[DONE])
    arguments = when(stories=PAIR, checks=CHECKS, commands=[], allow_no_verification=True)

    assert integrated(given, arguments) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
        [*BOTH, check(), story(), recorded_check(), repair((), True), verify((), True), story("done")],
    )


def test_a_repair_walk_error_propagates_and_leaves_the_story_started():
    given = Given(checked=FINDINGS, repairs=[SubtaskWalkError("the workflow refused the walk")])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        raised(SubtaskWalkError, "the workflow refused the walk"),
        [*BOTH, check(), story(), recorded_check(), repair()],
    )


def test_the_repair_walk_is_given_the_integrations_stop():
    stop = StopSignal()

    _, journal = integrated(Given(checked=FINDINGS, repairs=[DONE]), when(stories=PAIR, checks=CHECKS, stop=stop))

    walks = [entry for entry in journal if entry[0] == "walk_repair"]
    assert len(walks) == 1 and walks[0][-2] is stop


def test_a_broken_checker_after_a_resolved_conflict_re_records_the_story_escalated():
    given = Given(
        merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[DONE], checked=CheckVerdict("broken", None, "checker: command not found"),
    )

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), f"the check of the integrated branch could not run in {WT}: checker: command not found"),
        [*RESOLVED_B, check(), story("escalated")],
    )


def test_a_saved_repair_walk_is_resumed_and_no_new_check_is_made():
    given = Given(checked=FINDINGS, repairs=[DONE])

    assert integrated(given, when(stories=PAIR, checks=CHECKS, repair_from=SAVED_REPAIR)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
        [*BOTH, story(), recorded_check(), resumed_repair(), verify(), story("done")],
    )


def test_a_resumed_repair_that_does_not_finish_escalates_as_a_fresh_one_does():
    given = Given(checked=FINDINGS, repairs=[WalkEnd("escalated", "recheck", "1 finding(s) from the check")])

    assert integrated(given, when(stories=PAIR, checks=CHECKS, repair_from=SAVED_REPAIR)) == (
        IntegrateEscalation(None, (), NOT_CLEARED),
        [*BOTH, story(), recorded_check(), resumed_repair(), story("escalated")],
    )


def test_a_saved_repair_walk_is_ignored_without_a_checker():
    assert integrated(Given(), when(stories=PAIR, repair_from=SAVED_REPAIR)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), [*BOTH, verify()],
    )


CHECKED_RUN = RunConfig(check=CheckConfig(commands=["true"]))


def test_a_repair_resumed_from_a_checkpoint_of_another_digest_is_refused():
    repository = a_repository(profile=VERIFIED_PROFILE)
    w = wired(
        cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")],
        repository=repository,
        directories=[str(repository / ".claude/worktrees/t/task-c-00000000")],
    )
    settled = w.runs.settle(
        SettleRun(w.repository, card=w.ids["C"], branch_prefix="t", base_branch="main", isolation="none"),
    )
    assert isinstance(settled, RunSettled), settled
    result = w.runs.run(StartRun(
        RunCard(w.ids["C"], "t"), settled.root, settled.base_branch, commands=settled.settings.verify,
        launcher=settled.launcher,
    ))
    assert isinstance(result, RunReported), result
    records = w.app.ports.runs.records
    records.locate(w.repository)
    saved = records.run_checkpoint(result.report["run_id"], w.ids["C"])
    assert saved is not None and saved.workflow == "task", saved
    launched = list(w.agent.launches)

    walker = w.app.ports.runs.walker(a_run(config=CHECKED_RUN))
    with pytest.raises(CheckpointMismatchError, match=r"was saved under digest .*, but workflow 'repair' has digest"):
        walker.walk_repair(
            story_id=w.ids["S"], subtask=a_subtask_run(w.ids["C"]), repo_dir=w.repository, commands=("true",),
            extra_context={}, stop=None, resume_from=saved,
        )

    assert w.agent.launches == launched


UNSAVED = RunCheckpoint(
    run_id="20261006T120000Z-eee43099", card_id=a_card_uuid("cccc0001"), seq=3, workflow="task", digest="d",
    reason="turn", agent={},
)


@pytest.mark.parametrize("method", [
    pytest.param("walk_task", id="task"),
    pytest.param("walk_repair", id="repair"),
    pytest.param("walk_integrate", id="integrate"),
])
def test_a_walk_resumed_from_a_checkpoint_with_no_saved_time_is_refused(method):
    w = wired(repository=a_repository())
    walker = w.app.ports.runs.walker(a_run(config=CHECKED_RUN))
    arguments: dict[str, object] = {
        "story_id": a_card_uuid("cccc0000"), "subtask": a_subtask_run(UNSAVED.card_id), "repo_dir": w.repository,
        "commands": ("true",), "extra_context": {}, "stop": None, "resume_from": UNSAVED,
    }
    if method == "walk_task":
        arguments |= {
            "card": Card(id=UNSAVED.card_id, title="task", status="todo"),
            "parent_story": Card(id=a_card_uuid("cccc0000"), title="story", status="todo"),
            "stop": StopSignal(),
        }

    with pytest.raises(ValueError, match="carries no saved time") as raised:
        getattr(walker, method)(**arguments)

    assert (str(raised.value), w.agent.launches) == (
        f"checkpoint {UNSAVED.card_id}#3 carries no saved time to continue from", [],
    )
