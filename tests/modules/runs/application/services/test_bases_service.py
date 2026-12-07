from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.domain.bases import BaseResult
from unlit.modules.runs.domain.errors import (
    BaseFailed,
    CheckpointMismatchError,
    SubtaskWalkError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd

REPO = Path("/w/repo")
BRANCH = "m7/base-s9"
ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("s1", "s2"))
WT = Path("/w/repo/.claude/worktrees/m7/base-s9")
A, B, C = "m7/a", "m7/b", "m7/c"
SHA = "c0ffee" + "0" * 34
SHA_B = "b" * 40
SHA_X = "e" * 40
STORY = "s9"
SUITE = ("uv run pytest",)
STOP = StopSignal()
CHECKPOINT = "checkpoint 7 of base-s9"
RESUMED = "the tip it was resolving"
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
HELD = TipMerge(conflict=False, files=(), already_merged=True)
CONFLICT = TipMerge(conflict=True, files=("src/app.py", "README.md"), already_merged=False)
CONFLICT_C = TipMerge(conflict=True, files=("docs/c.md",), already_merged=False)
DONE = WalkEnd("done")
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
LEFT = f"The branch and worktree are left as they are in {WT}"
UNFINISHED = (
    f"a merge is already in progress in {WT}: an earlier conflict was never resolved. A human must finish it "
    f"-- resolve the conflict and commit in {WT} -- then relaunch."
)
NO_RESOLVER = (
    f"conflict merging m7/b into the merged base m7/base-s9 (src/app.py, README.md): no resolver is available, so the merge"
    f" is left in progress in {WT} for a human"
)
BASES = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
SUBTASK = SubtaskRun(card_id="base-s9", branch=BRANCH, base_branch=A, status="started", worktree_path=WT)
STORY_RECORDED = ("record_story", BASES)
SUBTASK_RECORDED = ("record_subtask", "bases", SUBTASK)
HEAD = ("resolve_ref", WT, "MERGE_HEAD")


@dataclass(frozen=True)
class Given:
    """The fakes' scripts, and whether `BasesService` is given a walker and records."""

    merges: Mapping[str, TipMerge | Exception] = field(default_factory=lambda: {B: CLEAN})
    ends: Sequence[WalkEnd | Exception] = ()
    refs: Mapping[str, bool] = field(default_factory=lambda: {A: True, B: True, C: True, SHA: True})
    resolved: Mapping[str, str | None | Exception] = field(default_factory=dict)
    ensured: Exception | None = None
    verdict: SuiteVerdict | Exception = SuiteVerdict("verified")
    walker: bool = True
    records: bool = True


def when(**changes: object) -> dict[str, object]:
    """The arguments of `build`: tips `A`, `B` of `ROOT` in `REPO`, `SUITE` as a list, no opt-out, story `STORY`, stop
    `STOP`, no checkpoint; `changes` applied."""
    arguments: dict[str, object] = {
        "root": ROOT, "tips": (A, B), "repo_dir": REPO, "commands": list(SUITE), "allow_no_verification": False,
        "story_id": STORY, "stop": STOP, "resume_from": None,
    }
    return arguments | changes


def refs(*tips: str) -> list[tuple]:
    return [("ref_exists", REPO, tip) for tip in tips]


def ensure(base: str = A) -> tuple:
    return ("ensure_worktree", BRANCH, base, WT, REPO)


def merge(tip: str, base: str = A) -> tuple:
    return ("merge_tip", REPO, WT, BRANCH, base, tip)


def verify(commands: tuple[str, ...] = SUITE, allow: bool = False) -> tuple:
    return ("verify_suite", WT, commands, allow)


def commit(tip: str) -> tuple:
    return ("resolve_ref", WT, f"{tip}^{{commit}}")


def walk(tip: str, files: Sequence[str] = (), resume_from: object | None = None) -> tuple:
    context = {
        "merge_tip": tip, "conflict_files": list(files), "suite_cmds": list(SUITE), "allow_no_verification": False,
        "caller_provided": False, "provided_verification": None,
    }
    return ("walk_integrate", "bases", SUBTASK, REPO, SUITE, context, STOP, resume_from)


def failed(detail: str, stopped: bool = False) -> tuple:
    return ("BaseFailed", detail, stopped)


def raised(error: type[Exception], message: str) -> tuple:
    return (error.__name__, message, None)


CUT = [*refs(A, B), ensure()]


def built(given: Given, arguments: dict[str, object]) -> tuple[object, list[tuple]]:
    journal: list[tuple] = []
    steps = FakeWorkflowSteps(
        refs=given.refs, resolved=given.resolved, ensured=given.ensured, merges=given.merges, verdict=given.verdict,
        journal=journal,
    )
    walker = FakeSubtaskWalker(given.ends, journal) if given.walker else None
    records = FakeRunRecords(journal, caller_holds=True) if given.records else None
    try:
        outcome: object = BasesService(steps, walker, records).build(**arguments)
    except BaseFailed as error:
        outcome = failed(error.detail, error.stopped)
    except (ValueError, WorkflowStepError, SubtaskWalkError, CheckpointMismatchError) as error:
        outcome = (type(error).__name__, str(error), None)
    return outcome, journal


ROWS = [
    pytest.param(Given(walker=False, records=False), when(), BaseResult(BRANCH, (B,), (), ()), [*CUT, merge(B), verify()],
                 id="two clean tips merge into the base"),
    pytest.param(Given(merges={B: HELD}), when(), BaseResult(BRANCH, (), (B,), ()), [*CUT, merge(B), verify()],
                 id="a tip the base already holds is already merged"),
    pytest.param(Given(merges={A: HELD}), when(tips=(B, A)), BaseResult(BRANCH, (), (A,), ()),
                 [*refs(B, A), ensure(B), merge(A, B), verify()], id="a later tip inside the first is already merged"),
    pytest.param(Given(merges={SHA: CLEAN}), when(tips=(A, SHA)), BaseResult(BRANCH, (SHA,), (), ()),
                 [*refs(A, SHA), ensure(), merge(SHA), verify()], id="a tip given as a sha is reported as given"),
    pytest.param(Given(refs={A: True, B: False}), when(),
                 failed("cannot build the merged base m7/base-s9: blocker tip m7/b does not exist in /w/repo"), refs(A, B),
                 id="a missing later tip fails before anything is cut"),
    pytest.param(Given(refs={A: False, B: True}), when(),
                 failed("cannot build the merged base m7/base-s9: blocker tip m7/a does not exist in /w/repo"), refs(A, B),
                 id="a missing first tip fails before anything is cut"),
    pytest.param(Given(refs={A: False, B: False}), when(),
                 failed("cannot build the merged base m7/base-s9: blocker tip m7/a, m7/b does not exist in /w/repo"),
                 refs(A, B), id="two missing tips are both named"),
    pytest.param(Given(), when(tips=()),
                 raised(ValueError, "bases.build needs at least one blocker tip to build m7/base-s9, got none"), [],
                 id="no tips is refused before any port"),
    pytest.param(Given(), when(repo_dir=Path("repo")),
                 raised(ValueError, "worktree_for needs an absolute repo_dir, got PosixPath('repo')"), [],
                 id="a relative repository is refused before any port"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[DONE]), when(), BaseResult(BRANCH, (B,), (), (B,)),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files), verify()],
                 id="a conflict is resolved by the integrate resolver"),
    pytest.param(Given(), when(), BaseResult(BRANCH, (B,), (), ()), [*CUT, merge(B), verify()],
                 id="a clean build records and walks nothing"),
    pytest.param(Given(merges={B: CONFLICT, C: CONFLICT_C}, ends=[DONE, DONE]), when(tips=(A, B, C)),
                 BaseResult(BRANCH, (B, C), (), (B, C)),
                 [*refs(A, B, C), ensure(), merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files), merge(C),
                  SUBTASK_RECORDED, walk(C, CONFLICT_C.files), verify()],
                 id="two conflicts are each resolved under one card"),
    pytest.param(Given(merges={B: CONFLICT}, walker=False), when(), failed(NO_RESOLVER), [*CUT, merge(B)],
                 id="a conflict without a walker fails for a human"),
    pytest.param(Given(merges={B: CONFLICT}, records=False), when(), failed(NO_RESOLVER), [*CUT, merge(B)],
                 id="a conflict without records fails for a human"),
    pytest.param(Given(merges={B: CONFLICT}), when(story_id=None), failed(NO_RESOLVER), [*CUT, merge(B)],
                 id="a conflict without a story id fails for a human"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[WalkEnd("escalated", "resolve", "the resolver gave up")]), when(),
                 failed(f"the resolver did not finish merging m7/b into the merged base m7/base-s9: phase 'resolve' ended"
                        f" escalated (the resolver gave up). {LEFT}; a human must finish the merge there, then relaunch."),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files)],
                 id="an escalated resolver fails the base"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[WalkEnd("stopped", None, "stopped before verify")]), when(),
                 failed(f"the resolver merging m7/b into the merged base m7/base-s9 was stopped (stopped before verify). {LEFT},"
                        " with a parked checkpoint to continue from.", True),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files)],
                 id="a stopped resolver parks the base"),
    pytest.param(Given(merges={B: UnfinishedMergeError(str(WT), UNFINISHED)}), when(),
                 failed(f"cannot build the merged base m7/base-s9: {UNFINISHED}"), [*CUT, merge(B)],
                 id="an unfinished merge fails for a human"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[WalkEnd("escalated", "verify", RED)]), when(),
                 failed(f"the resolver did not finish merging m7/b into the merged base m7/base-s9: phase 'verify' ended"
                        f" escalated ({RED}). {LEFT}; a human must finish the merge there, then relaunch."),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files)],
                 id="an escalation at the resolver's verify fails the base"),
    pytest.param(Given(verdict=SuiteVerdict("missing", "no suite was given")), when(commands=[]),
                 failed("the merged base m7/base-s9 has no verification: no suite was given"), [*CUT, merge(B), verify(())],
                 id="a missing suite fails the base"),
    pytest.param(Given(), when(commands=[], allow_no_verification=True), BaseResult(BRANCH, (B,), (), ()),
                 [*CUT, merge(B), verify((), True)], id="an empty suite allowed to skip builds the base"),
    pytest.param(Given(verdict=SuiteVerdict("failed", RED)), when(),
                 failed(f"the merged base m7/base-s9 failed its verification in {WT}: {RED}"), [*CUT, merge(B), verify()],
                 id="a failing suite fails the base naming the worktree"),
    pytest.param(Given(merges={B: HELD}, ends=[DONE], resolved={"MERGE_HEAD": None}), when(resume_from=CHECKPOINT),
                 BaseResult(BRANCH, (), (B,), ()),
                 [*CUT, HEAD, STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT), merge(B), verify()],
                 id="a resume parked after its merge counts the tip already merged"),
    pytest.param(Given(merges={B: HELD}, ends=[DONE], resolved={"MERGE_HEAD": SHA_B, "m7/b^{commit}": SHA_B}),
                 when(resume_from=CHECKPOINT), BaseResult(BRANCH, (B,), (), (B,)),
                 [*CUT, HEAD, commit(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, (), CHECKPOINT), merge(B), verify()],
                 id="a resume mid-merge counts the tip merged and resolved"),
    pytest.param(Given(walker=False), when(resume_from=CHECKPOINT),
                 failed("cannot continue the resolver of the merged base m7/base-s9: continuing it needs a store, a story id"
                        f" and a runner factory; the worktree is left as it is in {WT}"),
                 CUT, id="a resume without a resolver fails for a human"),
    pytest.param(Given(merges={B: HELD}, ends=[DONE], resolved={"MERGE_HEAD": SHA_X, "m7/b^{commit}": SHA_B}),
                 when(resume_from=CHECKPOINT), BaseResult(BRANCH, (), (B,), ()),
                 [*CUT, HEAD, commit(B), STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT), merge(B), verify()],
                 id="a resume naming no tip walks under the generic label"),
    pytest.param(Given(merges={B: WorkflowStepError("git merge exited 128")}), when(),
                 raised(WorkflowStepError, "git merge exited 128"), [*CUT, merge(B)],
                 id="a workflow step error propagates"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[SubtaskWalkError("a journal write gave up")]), when(),
                 raised(SubtaskWalkError, "a journal write gave up"),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files)],
                 id="a subtask walk error propagates"),
    pytest.param(Given(ends=[CheckpointMismatchError("saved under another digest")], resolved={"MERGE_HEAD": None}),
                 when(resume_from=CHECKPOINT), raised(CheckpointMismatchError, "saved under another digest"),
                 [*CUT, HEAD, STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT)],
                 id="a checkpoint mismatch propagates"),
    pytest.param(Given(resolved={"MERGE_HEAD": SHA_B, "m7/b^{commit}": None}), when(resume_from=CHECKPOINT),
                 raised(WorkflowStepError, f"m7/b does not name a commit in {WT}"), [*CUT, HEAD, commit(B)],
                 id="a resumed tip that names no commit is a workflow step error"),
    pytest.param(Given(merges={B: HELD, C: CONFLICT_C}, ends=[DONE, DONE], resolved={"MERGE_HEAD": None}),
                 when(tips=(A, B, C), resume_from=CHECKPOINT), BaseResult(BRANCH, (C,), (B,), (C,)),
                 [*refs(A, B, C), ensure(), HEAD, STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT), merge(B),
                  merge(C), SUBTASK_RECORDED, walk(C, CONFLICT_C.files), verify()],
                 id="a conflict after a resume records the story once"),
    pytest.param(Given(ensured=WorkflowStepError("the git lock of /w/repo is held by another holder")), when(),
                 raised(WorkflowStepError, "the git lock of /w/repo is held by another holder"), CUT,
                 id="a failed ensure propagates and merges nothing"),
    pytest.param(Given(ends=[WalkEnd("stopped", None, "stopped before verify")], resolved={"MERGE_HEAD": None}),
                 when(resume_from=CHECKPOINT),
                 failed(f"the resolver merging the tip it was resolving into the merged base m7/base-s9 was stopped (stopped"
                        f" before verify). {LEFT}, with a parked checkpoint to continue from.", True),
                 [*CUT, HEAD, STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT)],
                 id="a stopped resumed resolver parks the base under the generic label"),
    pytest.param(Given(verdict=ValueError(f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}")),
                 when(), raised(ValueError, f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}"),
                 [*CUT, merge(B), verify()], id="a refused verification propagates after the merges"),
]


@pytest.mark.parametrize("given, when, then, journal", ROWS)
def test_build(given, when, then, journal):
    assert built(given, when) == (then, journal)


def test_an_unfinished_merge_is_chained_to_the_failure():
    unfinished = UnfinishedMergeError(str(WT), UNFINISHED)
    service = BasesService(FakeWorkflowSteps(refs={A: True, B: True}, merges={B: unfinished}))
    with pytest.raises(BaseFailed) as caught:
        service.build(**when())
    assert (caught.value.__cause__, caught.value.stopped) == (unfinished, False)


def test_two_bases_in_one_run_record_the_same_bases_story():
    journal: list[tuple] = []
    steps = FakeWorkflowSteps(refs={A: True, B: True}, merges={B: CONFLICT})
    service = BasesService(steps, FakeSubtaskWalker([DONE, DONE]), FakeRunRecords(journal, caller_holds=True))
    service.build(**when())
    service.build(**when(story_id="s10"))
    assert journal == [
        STORY_RECORDED, SUBTASK_RECORDED,
        STORY_RECORDED, ("record_subtask", "bases", SUBTASK.model_copy(update={"card_id": "base-s10"})),
    ]
