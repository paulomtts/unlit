import contextlib
import dataclasses
import json
import subprocess
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO, fresh_sandbox
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Garbles, Play, Stops
from tests.modules.runs.application.wired import (
    VERIFIED_PROFILE,
    CardSeed,
    Wired,
    a_repository,
    events,
    git,
    wired,
)
from tests.modules.runs.builders import a_card_uuid, a_run, a_story_plan, a_subtask_plan, a_subtask_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.contract import RunCard, RunReported, RunSettled, SettleRun, StartRun
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError, WorkflowStepError
from unlit.modules.runs.domain.integration import IntegrateEscalation, IntegrateSuccess
from unlit.modules.runs.domain.models import CheckConfig, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint

BRANCH = "m7-integrate"
WT = worktree_for(REPO, BRANCH)
SUITE = ("uv run pytest",)
INTEGRATE = "integrate"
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
SEPARATE = {TIP_A: ["a.txt=a\n"], TIP_B: ["b.txt=b\n"], TIP_C: ["c.txt=c\n"]}
"""Three story tips that each add a file of their own, so every merge is clean."""
CONFLICTING = {
    TIP_A: ["src/app.py=a\n", "README.md=a\n", "docs/c.md=a\n"],
    TIP_B: ["src/app.py=b\n", "README.md=b\n"],
    TIP_C: ["docs/c.md=c\n"],
}
"""Three story tips where `TIP_B` conflicts with `TIP_A` on `README.md` and `src/app.py`, and `TIP_C` with `TIP_A` on
`docs/c.md`."""
FILES = ("README.md", "src/app.py")
FILES_C = ("docs/c.md",)
GREEN = a_result()
RED = a_result("1 failed", 1)
RED_DETAIL = "verification failed: uv run pytest — exit 1 — 1 failed"
FAILED = f"the integrated branch failed its final verification in {WT}: {RED_DETAIL}"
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
OVERWRITTEN = (
    "error: The following untracked working tree files would be overwritten by merge:\n\ta.txt\nPlease move or remove"
    " them before you merge.\nAborting\nMerge with strategy ort failed."
    f" (argv=['-C', '{WT}', 'merge', '--no-ff', '--no-edit', '{TIP_A}'], exit_code=2)"
)
RUN_ID = a_run().id
LEFT = f"The branch and worktree are left as they are in {WT}; a human must finish the merge there, then relaunch."
GARBLED = DATA / "unlit" / "runs" / RUN_ID / B_ID / "resolve.2" / "result.json"
GAVE_UP = (
    f"the resolver did not finish merging {TIP_B} into m7-integrate: phase 'resolve' ended escalated ({GARBLED} is not"
    f" valid JSON: Expecting value: line 1 column 1 (char 0)). {LEFT}"
)
PARKED = (
    f"the resolver did not finish merging {TIP_B} into m7-integrate: phase None ended stopped (stopped before verify)."
    f" {LEFT}"
)
CHECKS = CheckConfig(commands=["checker"])
CHECKED = RunConfig(check=CHECKS)
FOUND = a_result(json.dumps({"findings": [{"file": "src/app.py", "line": 3, "message": "unused import"}]}), 1)
CLEAN_CHECK = a_result('{"findings": []}')
NOT_FOUND = FileNotFoundError(2, "No such file or directory", "checker")
BROKEN = f"the check of the integrated branch could not run in {WT}: could not run checker: {NOT_FOUND} (argv=['checker'])"
CHECK_LEFT = (
    f"The branch and worktree are left as they are in {WT}; a human must fix what the check reports there and commit the"
    " fix, then resume the run."
)
CAPPED = DATA / "unlit" / "runs" / RUN_ID / "check" / "recheck.2" / "findings.json"
NOT_CLEARED = (
    "the fixer did not clear the check of m7-integrate: phase 'recheck' ended escalated (phase 'recheck' gate"
    " 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:\n- src/app.py:3: unused import\nAll"
    f" of them: {CAPPED}). {CHECK_LEFT}"
)
FIX_STOPPED = f"the fixer did not clear the check of m7-integrate: phase None ended stopped (stopped before fix). {CHECK_LEFT}"
RECHECK_STOPPED = (
    f"the fixer did not clear the check of m7-integrate: phase None ended stopped (stopped before recheck). {CHECK_LEFT}"
)
OTHER_DIGEST = "0" * 64
SAVED_REPAIR = RunCheckpoint(
    run_id=RUN_ID, card_id="check", seq=3, workflow="repair", digest="d-repair", reason="turn",
    agent={"queue": [{"kwargs": {"phase": "fix", "loop": 0}}]},
)
"""A checkpoint of a repair walk that no store holds: read only when a checker is given."""
RESUME = "the repair walk the run parked"
"""In place of `repair_from`: the checkpoint `Given.before` answers."""


@dataclass(frozen=True)
class Seen:
    """What the integration left: whether the integration worktree exists and holds a merge in progress, the tips the
    integration branch holds a merge commit of (oldest first), the agent phases launched in order, the integrate
    story's stored status (`None` when not recorded) and its subtasks with their stored statuses, how many times this
    call recorded the integrate story, and the commands run, in order: `suite` for the suite, `check` for the checker."""

    cut: bool = True
    merging: bool = False
    merges: tuple[str, ...] = ()
    phases: tuple[str, ...] = ()
    story: str | None = None
    subtasks: tuple[tuple[str, str], ...] = ()
    recorded: int = 0
    ran: tuple[str, ...] = ()


NOTHING = Seen(cut=False)
ALL = Seen(merges=(TIP_C, TIP_A, TIP_B), ran=("suite",))
BOTH = Seen(merges=(TIP_A, TIP_B), ran=("suite",))
RESOLVED_B = Seen(
    merges=(TIP_A, TIP_B), phases=("resolve",), story="done", subtasks=((B_ID, "done"),), recorded=2, ran=("suite", "suite"),
)


@dataclass(frozen=True)
class Given:
    """The real state an integration starts from: the story tips `a_repository` makes, the suite's and the checker's
    answers (a list is one answer per run), the agent's plays, the phase whose launch triggers the integration's stop,
    whether the stop is triggered before the call, the run's settings, whether the command runner knows the worktree as
    a folder, and what `before` does to the repository and the store first (it answers the checkpoint a `RESUME`
    continues)."""

    branches: Mapping[str, Sequence[str]] = field(default_factory=lambda: SEPARATE)
    suite: object = GREEN
    checker: object = CLEAN_CHECK
    plays: Mapping[str, Sequence[Play]] = field(default_factory=dict)
    stopping: str | None = None
    stopped: bool = False
    config: RunConfig = field(default_factory=lambda: CHECKED)
    known: bool = True
    before: Callable[[Wired, IntegrationService], RunCheckpoint | None] | None = None


def when(**changes: object) -> dict[str, object]:
    """The arguments of `integrate`: `CENSUS` in `REPO` on `main` under prefix `m7`, `SUITE` as a list, no opt-out;
    `changes` applied."""
    arguments: dict[str, object] = {
        "stories": CENSUS, "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m7", "commands": list(SUITE),
        "allow_no_verification": False,
    }
    return arguments | changes


def raised(error: type[Exception], message: str) -> tuple:
    return (error.__name__, message)


def a_stop(triggered: bool = False) -> StopSignal:
    stop = StopSignal()
    if triggered:
        stop.trigger(INTEGRATE)
    return stop


def merges() -> tuple[str, ...]:
    """The tips merged into `BRANCH`, oldest first, read from its merge commits; empty when `BRANCH` does not exist."""
    if not git(REPO, "branch", "--list", BRANCH).strip():
        return ()
    subjects = git(REPO, "log", "--merges", "--reverse", "--format=%s", BRANCH).splitlines()
    return tuple(subject.split("'")[1] for subject in subjects)


def merging() -> bool:
    """Whether a merge is in progress in `WT`."""
    if not WT.is_dir():
        return False
    return subprocess.run(["git", "-C", str(WT), "rev-parse", "-q", "--verify", "MERGE_HEAD"], capture_output=True).returncode == 0


def seen(w: Wired, kinds: Sequence[str]) -> Seen:
    loaded = w.app.ports.runs.records.load_run(RUN_ID)
    assert loaded is not None
    stories = [story for story in loaded.stories if story.card_id == INTEGRATE]
    ran = [argv for argv, _cwd, _env in w.fakes.commands.calls]
    return Seen(
        WT.is_dir(),
        merging(),
        merges(),
        tuple(launch.phase for launch in w.agent.launches),
        stories[0].status if stories else None,
        tuple((subtask.card_id, subtask.status) for story in stories for subtask in story.subtasks),
        kinds.count("story_upsert"),
        tuple("check" if "checker" in argv else "suite" for argv in ran),
    )


def service_of(w: Wired) -> IntegrationService:
    return w.integrations(w.app.ports.runs.records.load_run(RUN_ID))


@contextlib.contextmanager
def held_run(w: Wired, config: RunConfig) -> Iterator[IntegrationService]:
    """The integration service of the run `RUN_ID`, recorded in `REPO` with `config` and held until the block ends."""
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(RUN_ID, ()):
        records.record_run(a_run(config=config).model_copy(update={"repo_dir": REPO}))
        yield service_of(w)


def integrated(given: Given, arguments: dict[str, object]) -> tuple[object, Seen]:
    """The outcome of one `integrate` over the real program in a fresh sandbox, with the run `RUN_ID` recorded and
    held, and what it left."""
    fresh_sandbox()
    a_repository(given.branches)
    stop = a_stop(given.stopped)
    plays = dict(given.plays) | ({given.stopping: [Stops(stop, INTEGRATE)]} if given.stopping is not None else {})
    w = wired(
        plays=plays, commands=[(["pytest"], given.suite), (["checker"], given.checker)],
        directories=[str(WT)] if given.known else [],
    )
    with held_run(w, given.config) as service:
        checkpoint = given.before(w, service) if given.before is not None else None
        if arguments.get("repair_from") == RESUME:
            arguments = arguments | {"repair_from": checkpoint}
        start = len(events(w))
        try:
            outcome: object = service.integrate(**(arguments | {"stop": stop}))
        except (ValueError, WorkflowStepError, SubtaskWalkError, CheckpointMismatchError) as error:
            outcome = raised(type(error), str(error))
        return outcome, seen(w, [kind for _run, kind in events(w)[start:]])


def held(w: Wired, service: IntegrationService) -> None:
    """`BRANCH` already holds a merge of every tip, in `WT`, as an earlier integration left it."""
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), "main")
    for tip in (TIP_C, TIP_A, TIP_B):
        git(WT, "merge", "-q", "--no-ff", "--no-edit", tip)


def overwritten(w: Wired, service: IntegrationService) -> None:
    """`WT` made on `main`, holding an untracked `a.txt` the merge of `TIP_A` would overwrite."""
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), "main")
    (WT / "a.txt").write_text("in the way\n", encoding="utf-8")


def unfinished(w: Wired, service: IntegrationService) -> None:
    """`WT` made from `TIP_A`, with a conflicting merge of `TIP_B` started by hand and left in progress."""
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), TIP_A)
    with pytest.raises(subprocess.CalledProcessError):
        git(WT, "merge", "--no-edit", TIP_B)


def finished(w: Wired, service: IntegrationService) -> None:
    """`BRANCH` in `WT` holds `TIP_A`, and a person finished the conflicting merge of `TIP_B` keeping `TIP_A`'s side."""
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), "main")
    git(WT, "merge", "-q", "--no-ff", "--no-edit", TIP_A)
    with pytest.raises(subprocess.CalledProcessError):
        git(WT, "merge", "--no-edit", TIP_B)
    git(WT, "checkout", "--ours", "--", ".")
    git(WT, "commit", "-q", "-a", "--no-edit")


def parked(w: Wired, service: IntegrationService) -> RunCheckpoint | None:
    """An earlier integration of `PAIR` with `CHECKS` whose repair walk was stopped before `fix`; answers the checkpoint
    it parked, and forgets the launches and commands it made."""
    service.integrate(**when(stories=PAIR, checks=CHECKS), stop=a_stop(True))
    w.agent.launches.clear()
    w.fakes.commands.calls.clear()
    return w.app.ports.runs.records.latest_checkpoint("check")


def mismatched(w: Wired, service: IntegrationService) -> RunCheckpoint | None:
    checkpoint = parked(w, service)
    assert checkpoint is not None
    return dataclasses.replace(checkpoint, digest=OTHER_DIGEST)


def repair_digest() -> str:
    return wired(repository=REPO).app.ports.runs.steps.workflow_digests(2, None)["repair"]


ROWS = [
    pytest.param(Given(), when(), IntegrateSuccess(BRANCH, WT, ORDER, ()), ALL,
                 id="clean tips merge in level then census order and walk nothing"),
    pytest.param(Given(suite=RED), when(), IntegrateEscalation(None, (), FAILED), ALL,
                 id="a failing final verification escalates after the merges"),
    pytest.param(Given(), when(commands=[]), IntegrateEscalation(None, (), MISSING), dataclasses.replace(ALL, ran=()),
                 id="empty commands without the opt-out escalate after merging"),
    pytest.param(Given(), when(commands=[], allow_no_verification=True), IntegrateSuccess(BRANCH, WT, ORDER, ()),
                 dataclasses.replace(ALL, ran=()), id="empty commands with the opt-out skip the final check"),
    pytest.param(Given(before=held), when(), IntegrateSuccess(BRANCH, WT, ORDER, ()), ALL,
                 id="an already integrated milestone is a no-op"),
    pytest.param(Given(before=overwritten), when(), raised(WorkflowStepError, OVERWRITTEN), Seen(merges=(TIP_C,)),
                 id="a failing merge propagates the workflow's error"),
    pytest.param(Given(branches={TIP_C: ["c.txt=c\n"]}), when(),
                 IntegrateEscalation(A_ID, (), f"cannot integrate into m7-integrate: story tip {TIP_A}, {TIP_B} does not exist in {REPO}"),
                 NOTHING, id="a missing story tip escalates before anything is merged"),
    pytest.param(Given(branches=CONFLICTING, before=unfinished), when(), IntegrateEscalation(C_ID, (), UNFINISHED),
                 Seen(merging=True), id="a merge already in progress escalates without walking"),
    pytest.param(Given(branches=CONFLICTING), when(stories=PAIR), IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)),
                 RESOLVED_B, id="a conflict is resolved under the integrate story"),
    pytest.param(Given(branches=CONFLICTING, plays={"resolve": [Garbles("not json")]}), when(stories=PAIR),
                 IntegrateEscalation(B_ID, FILES, GAVE_UP),
                 Seen(merging=True, merges=(TIP_A,), phases=("resolve", "resolve"), story="escalated",
                      subtasks=((B_ID, "escalated"),), recorded=2),
                 id="a resolver that does not finish escalates and leaves the merge for a person"),
    pytest.param(Given(branches=CONFLICTING, stopping="resolve"), when(stories=PAIR),
                 IntegrateEscalation(B_ID, FILES, PARKED),
                 Seen(merges=(TIP_A, TIP_B), phases=("resolve",), story="escalated", subtasks=((B_ID, "stopped"),),
                      recorded=2),
                 id="a stopped resolver walk escalates the same way"),
    pytest.param(Given(branches=CONFLICTING), when(stories=(A, B_FREE, C)),
                 IntegrateSuccess(BRANCH, WT, (A_ID, B_ID, C_ID), (B_ID, C_ID)),
                 Seen(merges=(TIP_A, TIP_B, TIP_C), phases=("resolve", "resolve"), story="done",
                      subtasks=((B_ID, "done"), (C_ID, "done")), recorded=2, ran=("suite",) * 3),
                 id="two conflicting tips walk once each under one integrate story"),
    pytest.param(Given(branches=CONFLICTING, before=finished), when(stories=PAIR),
                 IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), BOTH,
                 id="a relaunch after a person finished the merge succeeds without walking"),
    pytest.param(Given(branches=CONFLICTING, suite=[GREEN, RED]), when(stories=PAIR), IntegrateEscalation(None, (), FAILED),
                 dataclasses.replace(RESOLVED_B, story="escalated"),
                 id="a failing final verification after a resolved conflict re-records the integrate story escalated"),
    pytest.param(Given(), when(repo_dir=Path("repo")),
                 raised(ValueError, "worktree_for needs an absolute repo_dir, got PosixPath('repo')"), NOTHING,
                 id="a relative repository is refused before any port"),
    pytest.param(Given(), when(stories=(EMPTY,)), IntegrateSuccess(BRANCH, WT, (), ()), Seen(cut=False, ran=("suite",)),
                 id="no story with a tip still verifies once and succeeds"),
    pytest.param(Given(checker=FOUND, before=mismatched), when(stories=PAIR, checks=CHECKS, repair_from=RESUME),
                 lambda digest: raised(CheckpointMismatchError, f"checkpoint check#0 was saved under digest {OTHER_DIGEST},"
                                       f" but workflow 'repair' has digest {digest}"),
                 Seen(merges=(TIP_A, TIP_B), story="started", subtasks=(("check", "started"),), recorded=1),
                 id="a checkpoint mismatch propagates"),
    pytest.param(Given(), when(stories=iter(CENSUS)), IntegrateSuccess(BRANCH, WT, ORDER, ()), ALL,
                 id="a one-shot iterator of stories is read once"),
    pytest.param(Given(known=False), when(),
                 raised(ValueError, f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}"),
                 dataclasses.replace(ALL, ran=()), id="a refused final verification propagates after the merges"),
]


@pytest.mark.parametrize("given, when, then, left", ROWS)
def test_integrate(given, when, then, left):
    outcome, after = integrated(given, when)
    assert (outcome, after) == (then(repair_digest()) if callable(then) else then, left)


def test_a_second_integrate_on_the_same_service_records_the_integrate_story_again():
    a_repository(CONFLICTING)
    w = wired(commands=[(["pytest"], GREEN)], directories=[str(WT)])
    with held_run(w, CHECKED) as service:
        first = service.integrate(**when(stories=PAIR))
        git(REPO, "checkout", "-q", TIP_B)
        (REPO / "src" / "app.py").write_text("b again\n", encoding="utf-8")
        git(REPO, "commit", "-q", "-a", "-m", "b again")
        git(REPO, "checkout", "-q", "main")
        second = service.integrate(**when(stories=PAIR))
        after = seen(w, [kind for _run, kind in events(w)])

    resolved = IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,))
    assert (first, second, after) == (
        resolved, resolved,
        Seen(merges=(TIP_A, TIP_B, TIP_B), phases=("resolve", "resolve"), story="done", subtasks=((B_ID, "done"),),
             recorded=4, ran=("suite",) * 4),
    )


@pytest.mark.parametrize("allow", [
    pytest.param(False, id="no opt-out"),
    pytest.param(True, id="the opt-out"),
])
def test_the_resolver_is_given_the_tip_its_conflict_files_the_callers_suite_and_opt_out(allow):
    a_repository(CONFLICTING)
    stop = a_stop()
    w = wired(plays={"resolve": [Stops(stop, INTEGRATE)]}, directories=[str(WT)])
    with held_run(w, CHECKED) as service:
        outcome = service.integrate(**when(stories=PAIR, allow_no_verification=allow), stop=stop)
        checkpoint = w.app.ports.runs.records.latest_checkpoint(B_ID)

    assert checkpoint is not None
    bound = checkpoint.agent["context_pool"]["items"][0]["content"]
    given = {
        "merge_tip": TIP_B, "conflict_files": list(FILES), "suite_cmds": list(SUITE), "allow_no_verification": allow,
        "caller_provided": False, "provided_verification": None,
    }
    assert (outcome, {key: bound[key] for key in given}) == (IntegrateEscalation(B_ID, FILES, PARKED), given)


def test_the_integrate_story_and_its_subtasks_are_stored_whole_and_the_merged_branches_are_untouched():
    a_repository(CONFLICTING)
    w = wired(commands=[(["pytest"], GREEN), (["checker"], [FOUND, CLEAN_CHECK])], directories=[str(WT)])
    before = git(REPO, "rev-parse", "main", TIP_A, TIP_B, TIP_C)
    with held_run(w, CHECKED) as service:
        service.integrate(**when(stories=PAIR, checks=CHECKS))
        run = w.app.ports.runs.records.load_run(RUN_ID)

    assert run is not None
    [story] = [story for story in run.stories if story.card_id == INTEGRATE]
    stored = story.model_copy(update={"subtasks": [sub.model_copy(update={"phases": []}) for sub in story.subtasks]})
    assert (stored, git(REPO, "rev-parse", "main", TIP_A, TIP_B, TIP_C)) == (
        StoryRun(card_id=INTEGRATE, title="Integrate", level=0, status="done", tip_branch=BRANCH, subtasks=[
            SubtaskRun(card_id=card_id, branch=BRANCH, base_branch="main", status="done", worktree_path=WT)
            for card_id in (B_ID, "check")
        ]),
        before,
    )


def test_without_a_checker_integrate_makes_the_calls_it_made():
    clean = integrated(Given(), when(stories=PAIR))
    resolved = integrated(Given(branches=CONFLICTING), when(stories=PAIR))

    assert (clean, resolved) == (
        (IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), BOTH),
        (IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)), RESOLVED_B),
    )


def test_a_clean_check_records_nothing_and_verifies():
    assert integrated(Given(), when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), dataclasses.replace(BOTH, ran=("check", "suite")),
    )


def test_findings_walk_the_repair_then_verify():
    given = Given(checker=[FOUND, CLEAN_CHECK])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
        Seen(merges=(TIP_A, TIP_B), phases=("fix",), story="done", subtasks=(("check", "done"),), recorded=2,
             ran=("check", "check", "suite")),
    )


@pytest.mark.parametrize("given, detail, left", [
    pytest.param(Given(checker=FOUND), NOT_CLEARED,
                 Seen(merges=(TIP_A, TIP_B), phases=("fix", "fix"), story="escalated", subtasks=(("check", "escalated"),),
                      recorded=2, ran=("check",) * 3),
                 id="the fixer gave up"),
    pytest.param(Given(checker=FOUND, stopped=True), FIX_STOPPED,
                 Seen(merges=(TIP_A, TIP_B), story="escalated", subtasks=(("check", "stopped"),), recorded=2, ran=("check",)),
                 id="the repair walk was stopped"),
])
def test_a_repair_that_does_not_finish_escalates_naming_no_story(given, detail, left):
    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (IntegrateEscalation(None, (), detail), left)


def test_a_broken_checker_escalates():
    assert integrated(Given(checker=NOT_FOUND), when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), BROKEN), Seen(merges=(TIP_A, TIP_B), ran=("check",)),
    )


def test_the_check_runs_after_the_last_merge_and_before_the_verification():
    assert integrated(Given(), when(checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, ORDER, ()), dataclasses.replace(ALL, ran=("check", "suite")),
    )


@pytest.mark.parametrize("given, arguments, then, left", [
    pytest.param(Given(branches={TIP_B: ["b.txt=b\n"], TIP_C: ["c.txt=c\n"]}), when(checks=CHECKS),
                 IntegrateEscalation(A_ID, (), f"cannot integrate into m7-integrate: story tip {TIP_A} does not exist in {REPO}"),
                 NOTHING, id="a missing tip"),
    pytest.param(Given(branches=CONFLICTING, before=unfinished), when(checks=CHECKS),
                 IntegrateEscalation(C_ID, (), UNFINISHED), Seen(merging=True), id="an unfinished merge"),
    pytest.param(Given(branches=CONFLICTING, plays={"resolve": [Garbles("not json")]}), when(stories=PAIR, checks=CHECKS),
                 IntegrateEscalation(B_ID, FILES, GAVE_UP),
                 Seen(merging=True, merges=(TIP_A,), phases=("resolve", "resolve"), story="escalated",
                      subtasks=((B_ID, "escalated"),), recorded=2),
                 id="a resolver that did not finish"),
])
def test_an_escalation_before_the_merges_end_makes_no_check(given, arguments, then, left):
    assert integrated(given, arguments) == (then, left)


def test_a_repair_after_a_conflict_records_the_integrate_story_once():
    given = Given(branches=CONFLICTING, checker=[FOUND, CLEAN_CHECK])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)),
        Seen(merges=(TIP_A, TIP_B), phases=("resolve", "fix"), story="done", subtasks=((B_ID, "done"), ("check", "done")),
             recorded=2, ran=("suite", "check", "check", "suite")),
    )


def test_a_refused_check_propagates_before_anything_is_walked_or_verified():
    blank = CheckConfig(commands=[" "])
    refusal = f"check.run needs at least one checker command, got {(' ',)!r}"

    assert integrated(Given(), when(stories=PAIR, checks=blank)) == (
        raised(ValueError, refusal), Seen(merges=(TIP_A, TIP_B)),
    )


def test_a_failing_verification_after_a_done_repair_re_records_the_story_escalated():
    given = Given(checker=[FOUND, CLEAN_CHECK], suite=RED)

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), FAILED),
        Seen(merges=(TIP_A, TIP_B), phases=("fix",), story="escalated", subtasks=(("check", "done"),), recorded=2,
             ran=("check", "check", "suite")),
    )


def test_the_repair_is_given_the_callers_suite_and_opt_out():
    fresh_sandbox()
    a_repository(SEPARATE)
    w = wired(commands=[(["checker"], FOUND)], directories=[str(WT)])
    with held_run(w, CHECKED) as service:
        outcome = service.integrate(
            **when(stories=PAIR, checks=CHECKS, commands=[], allow_no_verification=True), stop=a_stop(True),
        )
        checkpoint = w.app.ports.runs.records.latest_checkpoint("check")

    assert checkpoint is not None
    [item] = checkpoint.agent["context_pool"]["items"]
    bound = {key: item["content"][key] for key in ("suite_cmds", "allow_no_verification", "caller_provided",
                                                    "provided_verification")}
    assert (outcome, bound) == (
        IntegrateEscalation(None, (), FIX_STOPPED),
        {"suite_cmds": [], "allow_no_verification": True, "caller_provided": False, "provided_verification": None},
    )


def test_a_repair_walk_error_propagates_and_leaves_the_story_started():
    given = Given(checker=FOUND, config=RunConfig())

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        raised(SubtaskWalkError, "the repair workflow needs a checker, and the walk was given none"),
        Seen(merges=(TIP_A, TIP_B), story="started", subtasks=(("check", "started"),), recorded=1, ran=("check",)),
    )


def test_the_repair_walk_is_given_the_integrations_stop():
    given = Given(checker=FOUND, stopping="fix")

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), RECHECK_STOPPED),
        Seen(merges=(TIP_A, TIP_B), phases=("fix",), story="escalated", subtasks=(("check", "stopped"),), recorded=2,
             ran=("check",)),
    )


def test_a_broken_checker_after_a_resolved_conflict_re_records_the_story_escalated():
    given = Given(branches=CONFLICTING, checker=NOT_FOUND)

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), BROKEN),
        Seen(merges=(TIP_A, TIP_B), phases=("resolve",), story="escalated", subtasks=((B_ID, "done"),), recorded=2,
             ran=("suite", "check")),
    )


def test_a_saved_repair_walk_is_resumed_and_no_new_check_is_made():
    given = Given(checker=[FOUND, CLEAN_CHECK], before=parked)

    assert integrated(given, when(stories=PAIR, checks=CHECKS, repair_from=RESUME)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
        Seen(merges=(TIP_A, TIP_B), phases=("fix",), story="done", subtasks=(("check", "done"),), recorded=2,
             ran=("check", "suite")),
    )


def test_a_resumed_repair_that_does_not_finish_escalates_as_a_fresh_one_does():
    given = Given(checker=FOUND, before=parked)

    assert integrated(given, when(stories=PAIR, checks=CHECKS, repair_from=RESUME)) == (
        IntegrateEscalation(None, (), NOT_CLEARED),
        Seen(merges=(TIP_A, TIP_B), phases=("fix", "fix"), story="escalated", subtasks=(("check", "escalated"),),
             recorded=2, ran=("check", "check")),
    )


def test_a_saved_repair_walk_is_not_resumed_once_work_was_taken_out_of_the_branch_it_repairs():
    outcome, left = integrated(
        Given(checker=[FOUND, CLEAN_CHECK], before=parked), when(stories=(A,), checks=CHECKS, repair_from=RESUME),
    )

    assert (outcome, left.merges, left.phases, left.ran) == (
        IntegrateSuccess(BRANCH, WT, (A_ID,), ()), (TIP_A,), (), ("check", "suite"),
    )


def test_a_saved_repair_walk_is_ignored_without_a_checker():
    assert integrated(Given(checker=FOUND), when(stories=PAIR, repair_from=SAVED_REPAIR)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), BOTH,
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


GATE_FULL = 'version = 1\n[resources]\nmode = "fixed"\nagents_max = 2\ngates_max = 1\n'
SLOT_STOPPED = (
    f"the final verification of the integrated branch in {WT} was stopped before it ran: slot wait interrupted by a"
    " stop request"
)


def test_a_stop_while_the_gate_slots_are_full_escalates_before_the_suite_runs():
    fresh_sandbox()
    a_repository(SEPARATE)
    w = wired(commands=[(["pytest"], GREEN)], directories=[str(WT)], governed=GATE_FULL)
    hold = w.app.ports.workflow.slots.claim("gate", None).hold
    assert hold is not None
    with held_run(w, RunConfig()) as service:
        outcome = service.integrate(**when(), stop=a_stop(True))

    assert (outcome, seen(w, ())) == (
        IntegrateEscalation(None, (), SLOT_STOPPED), Seen(merges=(TIP_C, TIP_A, TIP_B)),
    )
