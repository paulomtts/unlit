from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    SubtaskWalkError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.integration import IntegrateEscalation, IntegrateSuccess
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd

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


@dataclass(frozen=True)
class Given:
    """The fakes' scripts: the tips that do not exist, each tip's merge, the walker's ends in order, and the suite's
    verdict."""

    merges: Mapping[str, TipMerge | Exception] = field(default_factory=lambda: {TIP_A: CLEAN, TIP_B: CLEAN, TIP_C: CLEAN})
    ends: Sequence[WalkEnd | Exception] = ()
    verdict: SuiteVerdict | Exception = SuiteVerdict("verified")
    missing: tuple[str, ...] = ()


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


ALL = [*exists(TIP_C, TIP_A, TIP_B), merge(TIP_C), merge(TIP_A), merge(TIP_B)]
BOTH = [*exists(TIP_A, TIP_B), merge(TIP_A), merge(TIP_B)]
RESOLVED_B = [*BOTH, story(), recorded(B_ID), walk(B_ID, TIP_B, CONFLICT.files)]


def integrated(given: Given, arguments: dict[str, object]) -> tuple[object, list[tuple]]:
    journal: list[tuple] = []
    refs = {tip: tip not in given.missing for tip in (TIP_A, TIP_B, TIP_C)}
    steps = FakeWorkflowSteps(refs=refs, merges=given.merges, verdict=given.verdict, journal=journal)
    service = IntegrationService(steps, FakeSubtaskWalker(given.ends, journal), FakeRunRecords(journal, caller_holds=True))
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
