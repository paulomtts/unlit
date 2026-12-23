import dataclasses
import subprocess
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Garbles, Play
from tests.modules.runs.application.wired import Wired, a_repository, git, wired
from tests.modules.runs.builders import a_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.domain.bases import BaseResult
from unlit.modules.runs.domain.errors import (
    BaseFailed,
    CheckpointMismatchError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan

BRANCH = "m7/base-s9"
ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("s1", "s2"))
WT = worktree_for(REPO, BRANCH)
A, B, C, D = "m7/a", "m7/b", "m7/c", "m7/d"
HELD, OUTER = "m7/held", "m7/outer"
STORY = "s9"
SUITE = ("uv run pytest",)
RED = a_result("1 failed", 1)
OTHER_DIGEST = "0" * 64
BRANCHES = {
    A: ["src/app.py=a\n", "README.md=a\n"],
    B: ["src/app.py=b\n", "README.md=b\n"],
    C: ["README.md=c\n"],
    D: ["d.txt=d\n"],
    HELD: [],
    OUTER: ["outer"],
}
CUT_FROM = {HELD: A, OUTER: A}
PARKED = "the checkpoint the stopped resolver parked"
RUN_ID = a_run().id
GARBLED = DATA / "unlit" / "runs" / RUN_ID / "base-s9" / "resolve.2" / "result.json"
GONE, LOST = "m7/gone", "m7/lost"
TREE = "m7/tree"
RESUMED = "the tip it was resolving"
RED_DETAIL = "verification failed: uv run pytest — exit 1 — 1 failed"
LEFT = f"The branch and worktree are left as they are in {WT}"
UNFINISHED = (
    f"a merge is already in progress in {WT}: an earlier conflict was never resolved. A human must finish it -- resolve"
    f" the conflict and commit in {WT} -- then relaunch."
)
NO_RESOLVER = (
    "conflict merging m7/b into the merged base m7/base-s9 (README.md, src/app.py): no resolver is available, so the"
    f" merge is left in progress in {WT} for a human"
)
NO_SUITE = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask — Ship would"
    " run zero commands and still report success. The caller passed an empty verification.fullSuite; the orchestrator"
    " discovers these from origin/<baseBranch>, so check that the base branch actually documents its test commands."
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed"
    " unverified on purpose."
)


@dataclass(frozen=True)
class Seen:
    """What the build left: whether the base's worktree exists, the tips the base's branch holds a merge commit of
    (oldest first), the agent phases launched in order, the subtasks recorded under the story `bases`, and the folders
    the suite ran in."""

    cut: bool
    merges: tuple[str, ...]
    phases: tuple[str, ...]
    recorded: tuple[str, ...]
    suites: tuple[str, ...]


NOTHING = Seen(False, (), (), (), ())
CLEAN = Seen(True, (D,), (), (), (str(WT),))
UNMERGED = Seen(True, (), (), (), (str(WT),))
CUT = Seen(True, (), (), (), ())
MERGED = Seen(True, (D,), (), (), ())
RESOLVED = Seen(True, (B,), ("resolve",), ("base-s9",), (str(WT), str(WT)))


@dataclass(frozen=True)
class Given:
    """The real state a build starts from: the resolver's plays, the suite's answer, whether the worktree is a folder
    the command runner knows, whether the stop is triggered, what `before` does to the repository and the store first
    (it answers the checkpoint a `PARKED` resume continues), and whether `BasesService` is given a walker and records."""

    plays: Mapping[str, Sequence[Play]] = field(default_factory=dict)
    suite: object = field(default_factory=a_result)
    known: bool = True
    stopped: bool = False
    before: Callable[["Rig"], RunCheckpoint | None] | None = None
    walker: bool = True
    records: bool = True


@dataclass(frozen=True)
class Rig:
    w: Wired
    run: Run


def when(**changes: object) -> dict[str, object]:
    """The arguments of `build`: tips `A`, `D` of `ROOT` in `REPO`, `SUITE` as a list, no opt-out, story `STORY`, no
    checkpoint; `changes` applied."""
    arguments: dict[str, object] = {
        "root": ROOT, "tips": (A, D), "repo_dir": REPO, "commands": list(SUITE), "allow_no_verification": False,
        "story_id": STORY, "resume_from": None,
    }
    return arguments | changes


@contextmanager
def a_rig(given: Given = Given()) -> Iterator[Rig]:
    a_repository(BRANCHES, cut_from=CUT_FROM)
    git(REPO, "tag", TREE, f"{A}^{{tree}}")
    w = wired(
        plays=given.plays,
        commands=[(["pytest"], given.suite)],
        directories=[str(WT), str(worktree_for(REPO, "m7/base-s10"))] if given.known else [],
    )
    run = a_run().model_copy(update={"repo_dir": REPO})
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(run.id, ()):
        records.record_run(run)
        yield Rig(w, run)


def service(rig: Rig, walker: bool = True, records: bool = True) -> BasesService:
    ports = rig.w.app.ports.runs
    return BasesService(ports.steps, ports.walker(rig.run) if walker else None, ports.records if records else None)


def a_stop(triggered: bool) -> StopSignal:
    stop = StopSignal()
    if triggered:
        stop.trigger(STORY)
    return stop


def seen(rig: Rig) -> Seen:
    loaded = rig.w.app.ports.runs.records.load_run(rig.run.id)
    assert loaded is not None
    bases = [story for story in loaded.stories if story.card_id == "bases"]
    return Seen(
        WT.is_dir(),
        merges(),
        tuple(launch.phase for launch in rig.w.agent.launches),
        tuple(subtask.card_id for story in bases for subtask in story.subtasks),
        tuple(cwd for argv, cwd, _env in rig.w.fakes.commands.calls if "pytest" in argv),
    )


def merges() -> tuple[str, ...]:
    """The tips merged into `BRANCH`, oldest first, read from its merge commits; empty when `BRANCH` does not exist."""
    if not git(REPO, "branch", "--list", BRANCH).strip():
        return ()
    subjects = git(REPO, "log", "--merges", "--reverse", "--format=%s", BRANCH).splitlines()
    return tuple(subject.split("'")[1] for subject in subjects)


def parked(tips: Sequence[str]) -> Callable[[Rig], RunCheckpoint | None]:
    """A build of `tips` whose resolver is stopped before it runs, leaving its conflict in progress in `WT`; answers
    the checkpoint it parked, and forgets the launches and suite runs it made."""
    def before(rig: Rig) -> RunCheckpoint | None:
        with pytest.raises(BaseFailed):
            service(rig).build(**when(tips=tuple(tips)), stop=a_stop(True))
        rig.w.agent.launches.clear()
        rig.w.fakes.commands.calls.clear()
        return rig.w.app.ports.runs.records.latest_checkpoint("base-s9")
    return before


def committed(tips: Sequence[str]) -> Callable[[Rig], RunCheckpoint | None]:
    """`parked(tips)`, then a person finishes the merge in `WT` keeping the base's side."""
    def before(rig: Rig) -> RunCheckpoint | None:
        checkpoint = parked(tips)(rig)
        git(WT, "checkout", "--ours", "--", ".")
        git(WT, "commit", "-q", "-a", "--no-edit")
        return checkpoint
    return before


def mismatched(rig: Rig) -> RunCheckpoint | None:
    checkpoint = parked((A, B))(rig)
    assert checkpoint is not None
    return dataclasses.replace(checkpoint, digest=OTHER_DIGEST)


def untracked(rig: Rig) -> None:
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), A)
    (WT / "d.txt").write_text("in the way\n", encoding="utf-8")


def a_file_at_the_worktree(rig: Rig) -> None:
    WT.parent.mkdir(parents=True)
    WT.write_text("not a worktree\n", encoding="utf-8")


def unfinished(rig: Rig) -> None:
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), A)
    with pytest.raises(subprocess.CalledProcessError):
        git(WT, "merge", "--no-edit", B)


def base_failed(detail: str, stopped: bool = False) -> tuple:
    return ("BaseFailed", detail, stopped)


def failed(detail: str) -> tuple:
    return base_failed(f"cannot build the merged base m7/base-s9: {detail}")


def raised(error: type[Exception], message: str) -> tuple:
    return (error.__name__, message, None)


def built(given: Given, arguments: dict[str, object]) -> tuple[object, Seen, str]:
    """The outcome of the build `given` and `arguments` describe, what it left, and the digest of the `integrate`
    workflow the program walks."""
    with a_rig(given) as rig:
        checkpoint = given.before(rig) if given.before is not None else None
        if arguments["resume_from"] == PARKED:
            arguments = arguments | {"resume_from": checkpoint}
        try:
            outcome: object = service(rig, given.walker, given.records).build(**arguments, stop=a_stop(given.stopped))
        except BaseFailed as error:
            outcome = ("BaseFailed", error.detail, error.stopped)
        except (ValueError, WorkflowStepError, CheckpointMismatchError) as error:
            outcome = (type(error).__name__, str(error), None)
        return outcome, seen(rig), rig.w.app.ports.runs.steps.workflow_digests(None, None)["integrate"]


ROWS = [
    pytest.param(Given(walker=False, records=False), when(), BaseResult(BRANCH, (D,), (), ()), CLEAN,
                 id="two clean tips merge into the base"),
    pytest.param(Given(), when(tips=(A, HELD)), BaseResult(BRANCH, (), (HELD,), ()), UNMERGED,
                 id="a tip the base already holds is already merged"),
    pytest.param(Given(), when(tips=(OUTER, A)), BaseResult(BRANCH, (), (A,), ()), UNMERGED,
                 id="a later tip inside the first is already merged"),
    pytest.param(Given(), when(tips=(A, GONE)), failed(f"blocker tip {GONE} does not exist in {REPO}"), NOTHING,
                 id="a missing later tip fails before anything is cut"),
    pytest.param(Given(), when(tips=(GONE, D)), failed(f"blocker tip {GONE} does not exist in {REPO}"), NOTHING,
                 id="a missing first tip fails before anything is cut"),
    pytest.param(Given(), when(tips=(GONE, LOST)), failed(f"blocker tip {GONE}, {LOST} does not exist in {REPO}"),
                 NOTHING, id="two missing tips are both named"),
    pytest.param(Given(), when(tips=()),
                 raised(ValueError, "bases.build needs at least one blocker tip to build m7/base-s9, got none"), NOTHING,
                 id="no tips is refused before any port"),
    pytest.param(Given(), when(repo_dir=Path("repo")),
                 raised(ValueError, "worktree_for needs an absolute repo_dir, got PosixPath('repo')"), NOTHING,
                 id="a relative repository is refused before any port"),
    pytest.param(Given(), when(tips=(A, B)), BaseResult(BRANCH, (B,), (), (B,)), RESOLVED,
                 id="a conflict is resolved by the integrate resolver"),
    pytest.param(Given(), when(), BaseResult(BRANCH, (D,), (), ()), CLEAN, id="a clean build records and walks nothing"),
    pytest.param(Given(), when(tips=(A, B, C)), BaseResult(BRANCH, (B, C), (), (B, C)),
                 Seen(True, (B, C), ("resolve", "resolve"), ("base-s9",), (str(WT),) * 3),
                 id="two conflicts are each resolved under one card"),
    pytest.param(Given(walker=False), when(tips=(A, B)), base_failed(NO_RESOLVER), CUT,
                 id="a conflict without a walker fails for a human"),
    pytest.param(Given(records=False), when(tips=(A, B)), base_failed(NO_RESOLVER), CUT,
                 id="a conflict without records fails for a human"),
    pytest.param(Given(), when(tips=(A, B), story_id=None), base_failed(NO_RESOLVER), CUT,
                 id="a conflict without a story id fails for a human"),
    pytest.param(Given(plays={"resolve": [Garbles("not json")]}), when(tips=(A, B)),
                 base_failed(f"the resolver did not finish merging m7/b into the merged base m7/base-s9: phase 'resolve'"
                             f" ended escalated ({GARBLED} is not valid JSON: Expecting value: line 1 column 1 (char 0))."
                             f" {LEFT}; a human must finish the merge there, then relaunch."),
                 Seen(True, (), ("resolve", "resolve"), ("base-s9",), ()),
                 id="an escalated resolver fails the base"),
    pytest.param(Given(stopped=True), when(tips=(A, B)),
                 base_failed(f"the resolver merging m7/b into the merged base m7/base-s9 was stopped (stopped before"
                             f" resolve). {LEFT}, with a parked checkpoint to continue from.", True),
                 Seen(True, (), (), ("base-s9",), ()), id="a stopped resolver parks the base"),
    pytest.param(Given(before=unfinished), when(), failed(UNFINISHED), CUT, id="an unfinished merge fails for a human"),
    pytest.param(Given(suite=RED), when(tips=(A, B)),
                 base_failed(f"the resolver did not finish merging m7/b into the merged base m7/base-s9: phase 'verify'"
                             f" ended escalated (phase 'verify' gate 'verification_passed_gate' failed:"
                             f" blocked=verification, detail={RED_DETAIL}). {LEFT}; a human must finish the merge there,"
                             " then relaunch."),
                 Seen(True, (B,), ("resolve",), ("base-s9",), (str(WT),)),
                 id="an escalation at the resolver's verify fails the base"),
    pytest.param(Given(), when(commands=[]), base_failed(f"the merged base m7/base-s9 has no verification: {NO_SUITE}"),
                 MERGED, id="a missing suite fails the base"),
    pytest.param(Given(), when(commands=[], allow_no_verification=True), BaseResult(BRANCH, (D,), (), ()), MERGED,
                 id="an empty suite allowed to skip builds the base"),
    pytest.param(Given(suite=RED), when(),
                 base_failed(f"the merged base m7/base-s9 failed its verification in {WT}: {RED_DETAIL}"), CLEAN,
                 id="a failing suite fails the base naming the worktree"),
    pytest.param(Given(before=committed((A, B))), when(tips=(A, B), resume_from=PARKED),
                 BaseResult(BRANCH, (), (B,), ()), RESOLVED,
                 id="a resume parked after its merge counts the tip already merged"),
    pytest.param(Given(before=parked((A, B))), when(tips=(A, B), resume_from=PARKED), BaseResult(BRANCH, (B,), (), (B,)),
                 RESOLVED, id="a resume mid-merge counts the tip merged and resolved"),
    pytest.param(Given(before=parked((A, B)), walker=False), when(tips=(A, B), resume_from=PARKED),
                 base_failed("cannot continue the resolver of the merged base m7/base-s9: no resolver is available; the"
                             f" worktree is left as it is in {WT}"),
                 Seen(True, (), (), ("base-s9",), ()), id="a resume without a resolver fails for a human"),
    pytest.param(Given(before=parked((A, C))), when(tips=(A, HELD), resume_from=PARKED),
                 BaseResult(BRANCH, (), (HELD,), ()), dataclasses.replace(RESOLVED, merges=(C,)),
                 id="a resume naming no tip walks under the generic label"),
    pytest.param(Given(before=untracked), when(),
                 raised(WorkflowStepError, "error: The following untracked working tree files would be overwritten by"
                        " merge:\n\td.txt\nPlease move or remove them before you merge.\nAborting\nMerge with strategy ort"
                        f" failed. (argv=['-C', '{WT}', 'merge', '--no-ff', '--no-edit', 'm7/d'], exit_code=2)"),
                 CUT, id="a workflow step error propagates"),
    pytest.param(Given(before=mismatched), when(tips=(A, B), resume_from=PARKED),
                 lambda digest: raised(CheckpointMismatchError, f"checkpoint base-s9#0 was saved under digest"
                                       f" {OTHER_DIGEST}, but workflow 'integrate' has digest {digest}"),
                 Seen(True, (), (), ("base-s9",), ()),
                 id="a checkpoint mismatch propagates"),
    pytest.param(Given(before=parked((A, C))), when(tips=(A, TREE), resume_from=PARKED),
                 raised(WorkflowStepError, f"{TREE} does not name a commit in {WT}"), Seen(True, (), (), ("base-s9",), ()),
                 id="a resumed tip that names no commit is a workflow step error"),
    pytest.param(Given(before=committed((A, B))), when(tips=(A, B, C), resume_from=PARKED),
                 BaseResult(BRANCH, (C,), (B,), (C,)), Seen(True, (B, C), ("resolve", "resolve"), ("base-s9",), (str(WT),) * 3),
                 id="a conflict after a resume records the story once"),
    pytest.param(Given(before=a_file_at_the_worktree), when(),
                 raised(WorkflowStepError, f"Preparing worktree (new branch 'm7/base-s9')\nfatal: '{WT}' already exists"
                        f" (argv=['-C', '{REPO}', 'worktree', 'add', '{WT}', '-b', 'm7/base-s9', 'm7/a'], exit_code=128)"),
                 NOTHING,
                 id="a failed ensure propagates and merges nothing"),
    pytest.param(Given(before=committed((A, B)), stopped=True), when(tips=(A, B), resume_from=PARKED),
                 base_failed(f"the resolver merging {RESUMED} into the merged base m7/base-s9 was stopped (stopped before"
                             f" resolve). {LEFT}, with a parked checkpoint to continue from.", True),
                 Seen(True, (B,), (), ("base-s9",), ()),
                 id="a stopped resumed resolver parks the base under the generic label"),
    pytest.param(Given(known=False), when(),
                 raised(ValueError, f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}"), MERGED,
                 id="a refused verification propagates after the merges"),
]


@pytest.mark.parametrize("given, when, then, left", ROWS)
def test_build(given, when, then, left):
    outcome, after, integrate = built(given, when)
    assert (outcome, after) == (then(integrate) if callable(then) else then, left)


def test_a_tip_given_as_a_sha_is_reported_as_given():
    with a_rig() as rig:
        sha = git(REPO, "rev-parse", D).strip()
        result = service(rig).build(**when(tips=(A, sha)), stop=a_stop(False))

    assert (result, git(WT, "rev-parse", "HEAD^2").strip()) == (BaseResult(BRANCH, (sha,), (), ()), sha)


def test_an_unfinished_merge_is_chained_to_the_failure():
    with a_rig() as rig:
        unfinished(rig)
        with pytest.raises(BaseFailed) as caught:
            service(rig).build(**when(), stop=a_stop(False))

    assert (type(caught.value.__cause__), str(caught.value.__cause__), caught.value.stopped) == (
        UnfinishedMergeError, UNFINISHED, False,
    )


def test_two_bases_in_one_run_record_the_same_bases_story():
    with a_rig() as rig:
        bases = service(rig)
        bases.build(**when(tips=(A, B)), stop=a_stop(False))
        bases.build(**when(root=RootPlan(kind="merged", branch="m7/base-s10", blockers=("s1", "s2")), tips=(A, B),
                           story_id="s10"), stop=a_stop(False))
        loaded = rig.w.app.ports.runs.records.load_run(rig.run.id)

    assert loaded is not None
    assert [(story.card_id, story.title, [subtask.card_id for subtask in story.subtasks]) for story in loaded.stories] == [
        ("bases", "Merged bases", ["base-s9", "base-s10"]),
    ]


GATE_FULL = 'version = 1\n[resources]\nmode = "fixed"\nagents_max = 2\ngates_max = 1\n'
SLOT_STOPPED = (
    f"the verification of the merged base {BRANCH} in {WT} was stopped before it ran: slot wait interrupted by a stop"
    " request"
)


@pytest.mark.parametrize("stopped, outcome, suites", [
    pytest.param(True, base_failed(SLOT_STOPPED, stopped=True), (), id="a stop parks the base before its suite runs"),
    pytest.param(False, BaseResult(BRANCH, (D,), (), ()), (str(WT),), id="without a stop the suite runs once a slot frees"),
])
def test_a_stop_while_the_gate_slots_are_full_parks_the_base(stopped, outcome, suites):
    a_repository(BRANCHES, cut_from=CUT_FROM)
    w = wired(commands=[(["pytest"], a_result())], directories=[str(WT)], governed=GATE_FULL)
    slots = w.app.ports.workflow.slots
    hold = slots.claim("gate", None).hold
    assert hold is not None
    w.fakes.sleeper.sleep = lambda seconds: slots.release(hold)
    bases = BasesService(w.app.ports.runs.steps)
    try:
        result: object = bases.build(**when(story_id=None), stop=a_stop(stopped))
    except BaseFailed as error:
        result = base_failed(error.detail, error.stopped)

    ran = tuple(cwd for argv, cwd, _env in w.fakes.commands.calls if "pytest" in argv)
    assert (result, merges(), ran) == (outcome, (D,), suites)
