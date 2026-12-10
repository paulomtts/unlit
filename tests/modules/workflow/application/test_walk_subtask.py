"""Use case: walk one subtask through its workflow, on the real controller over the edge fakes, in a held run: refused
before anything runs, refused at the run's journal, or walked from the start or from a saved checkpoint."""

import dataclasses
import json
import shutil
from collections.abc import Callable
from dataclasses import dataclass

import pytest

from tests.fakes.scripted_agent import Acts, Answers, Exits, Garbles, Passes, Play
from tests.modules.workflow.application.services.integrate_answers import add, counted, refs_argv
from tests.modules.workflow.application.services.worktree_answers import refs
from tests.modules.workflow.application.task_walk import (
    CARD,
    CARD_ID,
    COMMANDS,
    GATE_CONTEXT,
    PLAN_HASH,
    STORY,
    SUBTASK,
    TASK_AGENT_ROLES,
    Crash,
    Kept,
    agents_after,
    attempt_statuses,
    crash,
    events_after,
    head_seq,
    headed,
    parked,
    roles,
    saved,
    seeded,
    statuses,
    summary,
    tasking,
    walk,
)
from tests.modules.workflow.application.wired import BASE, BRANCH, REPO, WT, Wired, declared_workflows, running
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.application.logic.limit_wait import turn_allowance
from unlit.modules.workflow.application.logic.subtask_context import subtask_context
from unlit.modules.workflow.application.services.walk_service import NO_VERIFICATION
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    CheckpointMismatched,
    HarnessAssignment,
    SavedCheckpoint,
    SubtaskSummary,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.domain.dispatch import RunnerSettings
from unlit.modules.workflow.domain.errors import GitError
from unlit.modules.workflow.domain.prompt import RepoDocument, RepoDocuments

_REPO = str(REPO)
_WT = str(WT)
ALL = ("card, card_details, parent_story_details, branch, base, base_branch, worktree, repo_dir, commands, spec_path, "
       "plan_path")
RESERVED_WORKTREE = f"extra_context supplies 'worktree', which the engine owns (reserved: {ALL})"
RESERVED_SPEC_PATH = f"extra_context supplies 'spec_path', which the engine owns (reserved: {ALL})"
OTHER_DIGEST = "0" * 64
NO_CARD = ("phase 'plan', parameter 'plan_path': is declared as an input, but no card was supplied to expand "
           "'docs/superpowers/plans/{stem}.md' (the stem comes from the card's id and title)")
JOURNAL_REFUSED = ("the run journal refused the write: NoRunOpenError: this process holds no run to record into: a run's "
                   "records are written by the process that runs it")
BROKEN = GitError("fatal: not a git repository", argv=list(refs_argv(_REPO)), exit_code=128)
REPO_DOCUMENTS = RepoDocuments(WT, (RepoDocument(WT / "CLAUDE.md", "the claude doc\n"),))
IMPLEMENTED = Answers({"plan_hash": PLAN_HASH})
LIMIT_LINE = "You've hit your session limit\n"
AUDIT_PROMPT = {"path": ".unlit/prompts/audit.md", "text": "Audit the diff."}
ADVISED_UNVERIFIED = {
    "remove": ["spec", "validate_spec", "plan", "validate_plan"],
    "step": {"audit": {"prompt": AUDIT_PROMPT, "blocks": False, "after": "implement"}},
    "verify": False,
}
"""A `QUICK` flow with a non-blocking `audit` after `implement` and no `verify`."""
TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
"""The digest of the bundled `task` workflow."""
KILLED_IN_SPEC = "checkpoint #4 of run run-1"
"""How a resume names the checkpoint a walk killed at its first `spec` launch left."""
KILLED_IN_PLAN = "checkpoint #6 of run run-1"
"""How a resume names the checkpoint a walk killed at its first `plan` launch left."""
WALKED_TO_DONE = "checkpoint #14 of run run-1"
"""How a resume names the checkpoint a clean walk left."""
MISMATCH = f"checkpoint {CARD_ID}#6 was saved under digest {OTHER_DIGEST}, but workflow 'task' has digest {TASK_DIGEST}"
SPEC_ONWARD = ["spec_author", "spec_critic", "planner", "plan_critic", "coder", "reviewer"]


def label(checkpoint: SavedCheckpoint) -> str:
    return f"checkpoint #{checkpoint.seq} of run run-1"


def readded(named: str, phase: str) -> str:
    return f"{named}: worktree {WT} was missing and was added again for branch '{BRANCH}'; resuming at '{phase}'"


def readded_nothing_left(named: str) -> str:
    return f"{named}: worktree {WT} was missing and was added again for branch '{BRANCH}'; nothing is left to run"


def gone(named: str) -> str:
    return (f"{named} was not resumed (worktree {WT} is missing and branch '{BRANCH}' no longer exists); "
            "starting from the first phase")


def unrecoverable(named: str) -> str:
    return (f"{named} was not resumed (worktree {WT} is missing and could not be added again: GitError: {BROKEN}); "
            "starting from the first phase")


def ended(status: str, *, warnings: tuple[str, ...] = (), failed_phase: str | None = None,
          resumed_at: str | None = None) -> SubtaskSummary:
    """A summary holding only what a row states: the status, the warnings, the failed phase and the resumed phase."""
    return SubtaskSummary(status=status, warnings=list(warnings), failed_phase=failed_phase, resumed_at=resumed_at)


def outcome(result: WalkSubtaskResult) -> WalkSubtaskResult:
    """`result`, a `SubtaskWalked`'s summary cut to its status, warnings, failed phase and resumed phase."""
    if not isinstance(result, SubtaskWalked):
        return result
    found = result.summary
    return SubtaskWalked(ended(found.status, warnings=tuple(found.warnings), failed_phase=found.failed_phase,
                               resumed_at=found.resumed_at))


@dataclass(frozen=True)
class Walk:
    """The walk under test: the program, its result, and what the run held before it ran (its head event, the number
    of git calls and of launches)."""

    w: Wired
    result: WalkSubtaskResult
    seq: int = 0
    calls: int = 0
    launches: int = 0

    def calls_after(self) -> list[tuple[str, ...]]:
        return [tuple(argv) for argv in self.w.fakes.git.calls[self.calls:]]

    def roles_after(self) -> list[str]:
        return roles(self.w)[self.launches:]

    def wrote(self) -> tuple[list[str], bool, bool]:
        """What the walk did: the roles it launched, whether it asked git to add `WT` on `BRANCH`, and whether it
        recorded any event."""
        return self.roles_after(), add(_REPO, _WT, BRANCH) in self.calls_after(), events_after(self.w, self.seq) != []


def walked(w: Wired, **changes) -> Walk:
    """`walk(w, **changes)` as a `Walk`, what the run held read just before."""
    seq, calls, launches = head_seq(w), len(w.fakes.git.calls), len(w.agent.launches)
    result, _ = walk(w, **changes)
    return Walk(w, result, seq, calls, launches)


def killed_at(phase: str = "plan", then: Play = Passes(), plays: dict[str, list[Play]] | None = None,
              **changes) -> tuple[Wired, SavedCheckpoint]:
    """A walk, `changes` replacing `walk`'s fields, of a run whose head is recorded, killed at the first launch of
    `phase` (its next launch plays `then`; the other phases play `plays`): the program and the checkpoint the kill
    left."""
    w = tasking(plays={**(plays or {}), phase: [Acts(crash), then]})
    headed(w)
    with pytest.raises(Crash):
        walk(w, **changes)
    return w, saved(w)


def branch_gone(w: Wired) -> None:
    """Git, from now on, lists only `BASE`, adds `WT` on a new `BRANCH` cut from it, and counts no commit on it."""
    w.fakes.git.answers.update({
        refs_argv(_REPO): refs(BASE),
        add(_REPO, _WT, "-b", BRANCH, BASE): "",
        counted(_WT): "0\n",
    })


Given = tuple[Wired, SavedCheckpoint | None]
"""The program a row walks, and the checkpoint it resumes (`None` for a fresh walk)."""


def a_program() -> Given:
    return tasking(), None


def killed() -> Given:
    return killed_at()


def killed_in_spec_and_removed() -> Given:
    w, checkpoint = killed_at("spec")
    shutil.rmtree(WT)
    return w, checkpoint


def killed_on_a_gone_branch() -> Given:
    w, checkpoint = killed_at()
    shutil.rmtree(WT)
    branch_gone(w)
    return w, checkpoint


def killed_with_broken_refs() -> Given:
    w, checkpoint = killed_at()
    shutil.rmtree(WT)
    w.fakes.git.answers[refs_argv(_REPO)] = BROKEN
    return w, checkpoint


def killed_with_a_file_at_the_worktree() -> Given:
    w, checkpoint = killed_with_broken_refs()
    WT.write_text("not a folder", encoding="utf-8")
    return w, checkpoint


def done(removed: bool) -> Callable[[], Given]:
    def given() -> Given:
        w = tasking()
        walk(w)
        checkpoint = saved(w)
        if removed:
            shutil.rmtree(WT)
        return w, checkpoint
    return given


def walking(**changes) -> Callable[[Wired, SavedCheckpoint | None], Walk]:
    return lambda w, _: walked(w, **changes)


def resuming(**changes) -> Callable[[Wired, SavedCheckpoint | None], Walk]:
    return lambda w, checkpoint: walked(w, resume_from=checkpoint, **changes)


def resuming_forged(w: Wired, checkpoint: SavedCheckpoint | None) -> Walk:
    assert checkpoint is not None
    other = dataclasses.replace(checkpoint, checkpoint=dataclasses.replace(checkpoint.checkpoint, digest=OTHER_DIGEST))
    return walked(w, resume_from=other)


def walking_a_released_run(w: Wired, _: SavedCheckpoint | None) -> Walk:
    with running(w) as run:
        pass
    result = w.workflow.walk_subtask(WalkSubtask(
        workflow="task", story_id=STORY, subtask=SUBTASK, repo_dir=REPO, run=run, agents=AgentSettings("direct"),
        commands=COMMANDS, card=CARD, extra_context=GATE_CONTEXT,
    ))
    return Walk(w, result)


@pytest.mark.parametrize("given, when, then, wrote", [
    pytest.param(a_program, walking(), SubtaskWalked(ended("done")), (list(TASK_AGENT_ROLES), True, True),
                 id="a fresh walk returns the engine's summary"),
    pytest.param(a_program, walking(extra_context={**GATE_CONTEXT, "worktree": "/x"}),
                 WalkRefused(None, RESERVED_WORKTREE), ([], False, False), id="a reserved extra key is refused"),
    pytest.param(a_program, walking(extra_context={**GATE_CONTEXT, "spec_path": "docs/x.md"}),
                 WalkRefused(None, RESERVED_SPEC_PATH), ([], False, False),
                 id="a document path in the extra context is refused as reserved"),
    pytest.param(a_program, walking(card=None), WalkRefused("plan", NO_CARD), ([], False, False),
                 id="a document path input without a card is refused"),
    pytest.param(a_program, walking_a_released_run, WalkRefused(None, JOURNAL_REFUSED), ([], False, False),
                 id="an engine error is refused"),
    pytest.param(killed, resuming_forged, CheckpointMismatched(MISMATCH), ([], False, False),
                 id="a checkpoint of another digest is refused"),
    pytest.param(killed, resuming(), SubtaskWalked(ended("done", resumed_at="plan")),
                 (["planner", "plan_critic", "coder", "reviewer"], False, True),
                 id="a kept resume continues at its pending phase"),
    pytest.param(killed_in_spec_and_removed, resuming(subtask=dataclasses.replace(SUBTASK, worktree_path=None)),
                 SubtaskWalked(ended("done", resumed_at="spec")), (SPEC_ONWARD, False, True),
                 id="a resume with no worktree path is kept"),
    pytest.param(killed_in_spec_and_removed, resuming(),
                 SubtaskWalked(ended("done", warnings=(readded(KILLED_IN_SPEC, "spec"),), resumed_at="spec")),
                 (SPEC_ONWARD, True, True), id="a missing worktree on a surviving branch is re-added"),
    pytest.param(killed_on_a_gone_branch, resuming(), SubtaskWalked(ended("done", warnings=(gone(KILLED_IN_PLAN),))),
                 (list(TASK_AGENT_ROLES), False, True), id="a missing worktree on a gone branch starts over"),
    pytest.param(killed_with_broken_refs, resuming(),
                 SubtaskWalked(ended("escalated", warnings=(unrecoverable(KILLED_IN_PLAN),), failed_phase="worktree")),
                 ([], False, True), id="an ensure that fails starts over"),
    pytest.param(killed_with_a_file_at_the_worktree, resuming(),
                 SubtaskWalked(ended("escalated", warnings=(unrecoverable(KILLED_IN_PLAN),), failed_phase="worktree")),
                 ([], False, True), id="a worktree path that is a file is ensured and its refusal starts over"),
    pytest.param(done(False), resuming(), SubtaskWalked(ended("done")), ([], False, True),
                 id="a resume with no turn left is kept with no phase to resume at"),
    pytest.param(done(True), resuming(), SubtaskWalked(ended("done", warnings=(readded_nothing_left(WALKED_TO_DONE),))),
                 ([], True, True), id="a re-added worktree with no turn left says nothing is left to run"),
])
def test_walk_subtask(given, when, then, wrote):
    w, checkpoint = given()

    walked_through = when(w, checkpoint)

    assert (outcome(walked_through.result), walked_through.wrote()) == (then, wrote)


def test_a_walk_over_a_journal_that_takes_every_write_is_never_busy():
    w = tasking()

    result, _ = walk(w)

    assert (isinstance(result, WalkBusy), statuses(w)) == (False, ["done"])


def test_the_plan_carries_the_binding_extra_context_and_document_paths():
    w = tasking(files={WT / "CLAUDE.md": "the claude doc\n"})

    binding = seeded(parked(w, commands=("uv run pytest -q",), extra_context={"merge_tip": "abc"}))

    paths = document_paths(declared_workflows(w).task(), CARD)
    assert set(paths) == {"spec_path", "plan_path"}
    assert binding == (
        subtask_context(SUBTASK, REPO, ("uv run pytest -q",), card=CARD)
        | {"merge_tip": "abc"} | paths | {"repo_documents": REPO_DOCUMENTS}
    )


def test_the_binding_carries_the_repository_documents_the_reader_found():
    w = tasking(files={WT / "CLAUDE.md": "the claude doc\n"})

    assert seeded(parked(w))["repo_documents"] == REPO_DOCUMENTS


def test_the_plan_names_the_agent_after_the_run_and_the_card():
    assert parked(tasking()).checkpoint.agent["name"] == f"run-1:{CARD_ID}"


def test_the_deps_carry_the_runs_runners_and_its_one_stop():
    stop = StopSignal()
    w = tasking(plays={"explore": [Acts(lambda: stop.trigger(STORY))]})

    result, _ = walk(w, stop=stop)

    found = summary(result)
    assert (found.status, found.before_phase, found.warnings, saved(w).checkpoint.workflow) == (
        "stopped", "mark_in_progress", [], "task")


def test_the_runners_are_built_for_the_walks_story_card_run_and_stop():
    harness_map = {"coder": HarnessAssignment(harness="claude", model="haiku")}
    agents = AgentSettings("direct", harness_map=harness_map, harness_timeout=60, harness_timeouts={"plan": 90},
                           max_limit_wait_hours=2)
    w = tasking()

    result, run = walk(w, agents=agents)

    launched = list(zip(w.agent.launches, w.fakes.launcher.calls, strict=True))
    models = {launch.phase: argv[argv.index("--model") + 1] for launch, (_, argv, *_) in launched}
    assert summary(result).status == "done"
    assert [(mode, stdout) for _, (mode, _, _, _, stdout, _) in launched] == [
        ("direct", run.folder / CARD_ID / f"{launch.phase}.1" / "stdout.log") for launch, _ in launched]
    assert (models["implement"], models["review"]) == ("haiku", "opus")
    assert attempt_statuses(w, "explore") == ["started", "ok"]


def test_with_no_stop_the_agent_runner_gets_one_never_triggered():
    w = tasking(plays={"explore": [Exits(1, LIMIT_LINE), Passes()]})

    result, _ = walk(w, agents=AgentSettings("direct", max_limit_wait_hours=1.0))

    assert (summary(result).status, roles(w).count("explorer"), len(w.fakes.sleeper.sleeps) >= 1) == ("done", 2, True)


def first_turn_timeout(checkpoint: SavedCheckpoint) -> float:
    agent = checkpoint.checkpoint.agent
    return (agent.get("current_turn") or agent["queue"][0])["timeout"]


def test_the_turn_allowance_comes_from_the_agent_settings():
    waiting, plain = Kept(), Kept(run_id="run-2")
    w = tasking(plays={"explore": [Acts(waiting), Acts(plain)]})
    waiting.w = plain.w = w

    _, run = walk(w, agents=AgentSettings("direct", max_limit_wait_hours=1))
    walk(w, run_id="run-2", agents=AgentSettings("direct"))

    expected = turn_allowance(RunnerSettings(story_id=STORY, card_id=CARD_ID, run_folder=run.folder,
                                             launcher_mode="direct", max_limit_wait_hours=1))
    difference = first_turn_timeout(waiting.saved[0]) - first_turn_timeout(plain.saved[0])
    assert (difference, expected > 0) == (expected, True)


def test_the_launcher_timeout_is_the_runs_per_phase_seconds():
    w = tasking()

    walk(w, agents=AgentSettings("direct", harness_timeout=60, harness_timeouts={"plan": 90}))

    timeouts = {launch.phase: call[3] for launch, call in zip(w.agent.launches, w.fakes.launcher.calls, strict=True)}
    assert (timeouts["plan"], timeouts["spec"]) == (90, 60)


def test_a_kept_resume_hands_the_saved_agent_and_its_floor():
    turns = Kept()
    w, killed = killed_at(then=Acts(turns))
    turns.w = w
    mark = head_seq(w)

    result, run = walk(w, resume_from=killed)

    explored = (run.folder / CARD_ID / "explore.1" / "result.json").read_text(encoding="utf-8")
    found = summary(result)
    assert (found.status, found.resumed_at, agents_after(w, mark)[0], roles(w).count("explorer")) == (
        "done", "plan", "plan", 1)
    assert found.results["explore"] == json.loads(explored)
    assert (killed.checkpoint.floor, turns.saved[0].checkpoint.floor) == (
        Adoption("plan", 0, "run-1", 0), Adoption("plan", 0, "run-1", 1))


def test_a_declined_resume_still_frees_the_saved_name():
    w, killed = killed_at()
    shutil.rmtree(WT)
    branch_gone(w)
    launches = len(w.agent.launches)

    result, _ = walk(w, resume_from=killed)

    found = summary(result)
    assert (found.status, found.resumed_at, found.warnings, saved(w).checkpoint.floor) == (
        "done", None, [gone(label(killed))], None)
    assert roles(w)[launches:] == list(TASK_AGENT_ROLES)


def test_a_resume_names_the_new_agent_and_frees_the_saved_name():
    w, killed = killed_at()
    walk(w, run_id="run-2", resume_from=killed)
    shutil.rmtree(WT)
    branch_gone(w)

    walk(w, run_id="run-3", resume_from=killed)

    assert (saved(w, "run-2").checkpoint.agent["name"], saved(w, "run-3").checkpoint.agent["name"]) == (
        f"run-1:{CARD_ID}", f"run-3:{CARD_ID}")


def test_the_summary_carries_the_agent_runners_warnings_after_the_walks():
    w, killed = killed_at("implement", IMPLEMENTED, {"audit": [Garbles("not json")]}, task_edits=ADVISED_UNVERIFIED)
    shutil.rmtree(WT)

    result, _ = walk(w, resume_from=killed, task_edits=ADVISED_UNVERIFIED)

    warnings = summary(result).warnings
    assert len(warnings) == 3
    assert (warnings[0], warnings[1].startswith("advisory step 'audit' failed: "), warnings[2]) == (
        readded(label(killed), "implement"), True, NO_VERIFICATION.format(branch=BRANCH))


def test_the_integrate_workflow_is_walked_by_name():
    checkpoint = parked(tasking(), workflow="integrate", card=None)

    assert (checkpoint.checkpoint.workflow, "spec_path" in seeded(checkpoint)) == ("integrate", False)


UNCHECKED_KEYS = ["card", "card_details", "parent_story_details", "branch", "base", "base_branch", "worktree", "repo_dir",
                  "commands", "merge_tip", "plan_path", "spec_path", "repo_documents"]


def test_a_walk_without_a_checker_binds_what_it_bound():
    binding = seeded(parked(tasking(), extra_context={"merge_tip": "abc"}))

    assert list(binding) == sorted(UNCHECKED_KEYS)
    assert ("checks" in binding, "protected" in binding) == (False, False)


REPAIR_REFUSED = "the repair workflow needs a checker, and the walk was given none"
SUBTASK_KEYS = UNCHECKED_KEYS[:9]


def test_a_checked_walk_binds_the_checker_commands_and_the_protected_paths_last():
    binding = seeded(parked(tasking(), extra_context={"merge_tip": "abc"}, check_commands=("chk a",),
                            protected=("architecture/", "unlit.toml")))

    assert list(binding) == sorted([*UNCHECKED_KEYS, "checks", "protected"])
    assert (binding["checks"], binding["protected"]) == (["chk a"], ["unlit.toml", "architecture"])


def test_the_checker_wins_over_extra_context_keys_of_its_names():
    binding = seeded(parked(tasking(), extra_context={"checks": "x", "protected": "y"}, check_commands=("chk a",)))

    assert list(binding) == sorted([*SUBTASK_KEYS, "plan_path", "spec_path", "repo_documents", "checks", "protected"])
    assert (binding["checks"], binding["protected"]) == (["chk a"], ["unlit.toml"])


def test_without_a_checker_extra_keys_named_checks_and_protected_stay_as_given():
    binding = seeded(parked(tasking(), extra_context={"checks": "x", "protected": "y"}))

    assert list(binding) == sorted([*SUBTASK_KEYS, "checks", "protected", "plan_path", "spec_path", "repo_documents"])
    assert (binding["checks"], binding["protected"]) == ("x", "y")


def test_a_checked_task_walks_the_capped_workflow():
    w = tasking()
    workflows = declared_workflows(w)

    capped = parked(w, check_commands=("chk",), max_fixes=3).checkpoint
    unchecked = parked(w).checkpoint

    assert (capped.workflow, capped.digest) == ("task", workflows.task(3).digest())
    assert (unchecked.workflow, unchecked.digest) == ("task", workflows.task().digest())
    assert capped.digest != unchecked.digest


def test_an_integrate_walk_with_a_checker_is_still_integrate():
    w = tasking()

    checkpoint = parked(w, workflow="integrate", card=None, check_commands=("chk a",))

    binding = seeded(checkpoint)
    assert (checkpoint.checkpoint.workflow, checkpoint.checkpoint.digest) == (
        "integrate", declared_workflows(w).integrate().digest())
    assert (binding["checks"], binding["protected"]) == (["chk a"], ["unlit.toml"])


def test_a_checked_repair_walks_the_capped_repair_workflow():
    w = tasking()

    checkpoint = parked(w, workflow="repair", check_commands=("chk",), max_fixes=3).checkpoint

    assert (checkpoint.workflow, checkpoint.digest) == ("repair", declared_workflows(w).repair(3).digest())


def test_repair_without_a_checker_is_refused_before_anything_runs():
    w = tasking()

    result, _ = walk(w, workflow="repair", extra_context={"worktree": "/x"})

    assert (result, w.fakes.git.calls, w.agent.launches, events_after(w, 0)) == (
        WalkRefused(None, REPAIR_REFUSED), [], [], [])


def test_a_refused_protected_entry_raises_before_the_engine():
    w = tasking()

    with pytest.raises(ValueError, match="a protected path must be a relative path inside the repository"):
        walk(w, check_commands=("chk",), protected=("../out",))

    assert (w.fakes.git.calls, w.agent.launches, events_after(w, 0)) == ([], [], [])


def test_the_agent_runner_asks_the_walks_stop_during_a_limit_wait():
    stop = StopSignal()
    w = tasking(plays={"explore": [Acts(lambda: stop.trigger(STORY), Exits(1, LIMIT_LINE))]})

    result, _ = walk(w, stop=stop, agents=AgentSettings("direct", max_limit_wait_hours=1.0))

    found = summary(result)
    assert (found.status, found.before_phase, roles(w), w.fakes.sleeper.sleeps) == ("stopped", "explore", ["explorer"], [])
