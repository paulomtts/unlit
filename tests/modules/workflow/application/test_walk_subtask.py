"""Use case: walk one subtask through its workflow, refused before anything runs or handed to the engine."""

from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from tests.modules.workflow.application.helpers import (
    CARD,
    RUN,
    SAVED_NAME,
    STORY,
    TASK_DIGEST,
    Subtask,
    a_command,
    a_saved,
    walk_parts,
)
from tests.modules.workflow.application.services.declared_workflows import declared
from tests.modules.workflow.application.services.worktree_answers import (
    BASE,
    BRANCH,
    LIST,
    NO_ORIGIN,
    PROBE,
    REFS,
    REPO,
    WT,
    add,
    porcelain,
    refs,
    rev_list,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.application.logic.limit_wait import turn_allowance
from unlit.modules.workflow.application.logic.prompt import render_prompt
from unlit.modules.workflow.application.logic.subtask_context import subtask_context
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    CheckpointMismatched,
    CheckSettings,
    HarnessAssignment,
    SubtaskSummary,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
)
from unlit.modules.workflow.domain.dispatch import RunnerSettings
from unlit.modules.workflow.domain.errors import EngineError, GitError, JournalBusy
from unlit.modules.workflow.domain.prompt import RepoDocument, RepoDocuments
from unlit.modules.workflow.domain.step_run import StepSettings
from unlit.modules.workflow.domain.walk_plan import WalkPlan

ALL = ("card, card_details, parent_story_details, branch, base, base_branch, worktree, repo_dir, commands, spec_path, "
       "plan_path")
RESERVED_WORKTREE = f"extra_context supplies 'worktree', which the engine owns (reserved: {ALL})"
RESERVED_SPEC_PATH = f"extra_context supplies 'spec_path', which the engine owns (reserved: {ALL})"
ESCALATED = SubtaskSummary(status="escalated", failed_phase="plan", detail="red")
OTHER_DIGEST = "0" * 64
NO_CARD = ("phase 'plan', parameter 'plan_path': is declared as an input, but no card was supplied to expand "
           "'docs/superpowers/plans/{stem}.md' (the stem comes from the card's id and title)")
MISMATCH = f"checkpoint card-1#7 was saved under digest {OTHER_DIGEST}, but workflow 'task' has digest {TASK_DIGEST}"
LABEL = "checkpoint #7 of run run-0"
BROKEN = GitError("fatal: not a git repository", argv=list(REFS), exit_code=128)
READDED = f"{LABEL}: worktree {WT} was missing and was added again for branch '{BRANCH}'; resuming at 'plan'"
READDED_NOTHING_LEFT = f"{LABEL}: worktree {WT} was missing and was added again for branch '{BRANCH}'; nothing is left to run"
GONE = (f"{LABEL} was not resumed (worktree {WT} is missing and branch '{BRANCH}' no longer exists); starting from the "
        "first phase")
UNRECOVERABLE = (f"{LABEL} was not resumed (worktree {WT} is missing and could not be added again: GitError: {BROKEN}); "
                 "starting from the first phase")
SURVIVING = {REFS: refs(BASE, BRANCH), LIST: porcelain((REPO, BASE)), PROBE: NO_ORIGIN, add(WT, BRANCH): "",
             rev_list(): "1\n"}
GONE_BRANCH = {REFS: refs(BASE), LIST: porcelain((REPO, BASE)), PROBE: NO_ORIGIN, add(WT, "-b", BRANCH, BASE): "",
               rev_list(): "0\n"}
REPO_DOCUMENTS = RepoDocuments(Path(REPO), (RepoDocument(Path(REPO) / "CLAUDE.md", "the claude doc\n"),))
NO_TURN = {"name": SAVED_NAME, "current_turn": None, "queue": []}


def missing(answers) -> dict:
    """A worktree folder that is gone, and git answering `answers`."""
    return {"files": FakeFiles(), "git": FakeGitPort(answers)}


@pytest.mark.parametrize("given, when, then, walked, asked_git", [
    pytest.param({"engine": FakeSubtaskEngine(ESCALATED)}, {}, SubtaskWalked(ESCALATED), 1, False,
                 id="a fresh walk returns the engine's summary"),
    pytest.param({}, {"extra_context": {"worktree": "/x"}}, WalkRefused(None, RESERVED_WORKTREE), 0, False,
                 id="a reserved extra key is refused"),
    pytest.param({}, {"extra_context": {"spec_path": "docs/x.md"}}, WalkRefused(None, RESERVED_SPEC_PATH), 0, False,
                 id="a document path in the extra context is refused as reserved"),
    pytest.param({}, {"card": None}, WalkRefused("plan", NO_CARD), 0, False,
                 id="a document path input without a card is refused"),
    pytest.param({"engine": FakeSubtaskEngine(EngineError("r", phase="p"))}, {}, WalkRefused("p", "phase 'p': r"), 1, False,
                 id="an engine error is refused"),
    pytest.param({"engine": FakeSubtaskEngine(JournalBusy("busy"))}, {}, WalkBusy("busy"), 1, False,
                 id="a busy journal is busy"),
    pytest.param({}, {"resume_from": a_saved(digest=OTHER_DIGEST)}, CheckpointMismatched(MISMATCH), 0, False,
                 id="a checkpoint of another digest is refused"),
    pytest.param({}, {"resume_from": a_saved()}, SubtaskWalked(SubtaskSummary(resumed_at="plan")), 1, False,
                 id="a kept resume continues at its pending phase"),
    pytest.param({"files": FakeFiles()}, {"subtask": Subtask(worktree_path=None), "resume_from": a_saved()},
                 SubtaskWalked(SubtaskSummary(resumed_at="plan")), 1, False,
                 id="a resume with no worktree path is kept"),
    pytest.param(missing(SURVIVING), {"resume_from": a_saved()},
                 SubtaskWalked(SubtaskSummary(warnings=[READDED], resumed_at="plan")), 1, True,
                 id="a missing worktree on a surviving branch is re-added"),
    pytest.param(missing(GONE_BRANCH), {"resume_from": a_saved()}, SubtaskWalked(SubtaskSummary(warnings=[GONE])), 1, True,
                 id="a missing worktree on a gone branch starts over"),
    pytest.param(missing({REFS: BROKEN}), {"resume_from": a_saved()},
                 SubtaskWalked(SubtaskSummary(warnings=[UNRECOVERABLE])), 1, True,
                 id="an ensure that fails starts over"),
    pytest.param({"files": FakeFiles(files={Path(WT): "not a folder"}), "git": FakeGitPort({REFS: BROKEN})},
                 {"resume_from": a_saved()}, SubtaskWalked(SubtaskSummary(warnings=[UNRECOVERABLE])), 1, True,
                 id="a worktree path that is a file is ensured and its refusal starts over"),
    pytest.param({}, {"resume_from": a_saved(NO_TURN)}, SubtaskWalked(SubtaskSummary()), 1, False,
                 id="a resume with no turn left is kept with no phase to resume at"),
    pytest.param(missing(SURVIVING), {"resume_from": a_saved(NO_TURN)},
                 SubtaskWalked(SubtaskSummary(warnings=[READDED_NOTHING_LEFT])), 1, True,
                 id="a re-added worktree with no turn left says nothing is left to run"),
])
def test_walk_subtask(given, when, then, walked, asked_git):
    walk = walk_parts(**given)

    result = walk.controller.walk_subtask(a_command(**when))

    assert (result, len(walk.engine.plans), walk.git.calls != []) == (then, walked, asked_git)


def first_plan(**changes):
    walk = walk_parts()
    walk.controller.walk_subtask(a_command(**changes))
    return walk.engine.plans[0]


def test_the_plan_carries_the_binding_extra_context_and_document_paths():
    plan = first_plan(commands=("uv run pytest -q",), extra_context={"merge_tip": "abc"})

    paths = document_paths(plan.deps.workflow, CARD)
    assert set(paths) == {"spec_path", "plan_path"}
    assert dict(plan.binding) == (
        subtask_context(Subtask(), Path(REPO), ("uv run pytest -q",), card=CARD)
        | {"merge_tip": "abc"} | paths | {"repo_documents": REPO_DOCUMENTS}
    )


def test_the_binding_carries_the_repository_documents_the_reader_found():
    plan = first_plan()

    assert plan.binding["repo_documents"] == REPO_DOCUMENTS


def test_the_plan_names_the_agent_after_the_run_and_the_card():
    plan = first_plan()

    assert (plan.agent_name, plan.saved_agent, plan.stale_name) == ("run-1:card-1", None, None)


def test_the_deps_carry_the_runs_runners_and_its_one_stop():
    stop = StopSignal()

    deps = first_plan(stop=stop).deps

    assert deps.stop is stop
    assert (type(deps.steps), type(deps.agent_runner), type(deps.checkpoints)) == (
        StepRunnerService, AgentRunnerService, CheckpointService)
    assert (deps.render is render_prompt, deps.compiled, deps.store, deps.story_id, deps.subtask) == (
        True, None, None, STORY, Subtask())
    assert (deps.workflow.name, deps.warnings, deps.adopt) == ("task", [], None)


def test_a_walk_with_no_stop_hands_the_deps_none():
    assert first_plan().deps.stop is None


def test_the_runners_are_built_for_the_walks_story_card_run_and_stop():
    stop = StopSignal()
    harness_map = {"coder": HarnessAssignment(harness="claude", model="opus")}
    agents = AgentSettings("tmux", harness_map=harness_map, harness_timeout=60, harness_timeouts={"plan": 90},
                           max_limit_wait_hours=2)
    walk = walk_parts()

    walk.controller.walk_subtask(a_command(agents=agents, stop=stop))

    settings = RunnerSettings(story_id=STORY, card_id="card-1", run_folder=RUN.folder, launcher_mode="tmux",
                              harness_map=harness_map, harness_timeout=60, harness_timeouts={"plan": 90},
                              max_limit_wait_hours=2)
    assert walk.built == [("agent_runner", settings, stop), ("checkpoints", RUN),
                          ("steps", StepSettings(STORY, Subtask(), RUN))]
    assert walk.built[0][2] is stop


def test_with_no_stop_the_agent_runner_gets_one_never_triggered():
    walk = walk_parts()

    walk.controller.walk_subtask(a_command())

    runner_stop = walk.built[0][2]
    assert (isinstance(runner_stop, StopSignal), runner_stop.stop_requested()) == (True, False)


def test_the_turn_allowance_comes_from_the_agent_settings():
    waiting = first_plan(agents=AgentSettings("direct", max_limit_wait_hours=1)).deps.turn_allowance

    expected = turn_allowance(RunnerSettings(story_id=STORY, card_id="card-1", run_folder=RUN.folder,
                                             launcher_mode="direct", max_limit_wait_hours=1))
    assert (waiting, expected > 0, first_plan().deps.turn_allowance) == (expected, True, 0.0)


def test_the_launcher_timeout_is_the_runs_per_phase_seconds():
    plan = first_plan(agents=AgentSettings("direct", harness_timeout=60, harness_timeouts={"plan": 90}))

    assert (plan.launcher_timeout("plan"), plan.launcher_timeout("spec")) == (90, 60)


def test_a_kept_resume_hands_the_saved_agent_and_its_floor():
    floor = Adoption("plan", 0, "run-0", 2)
    saved = a_saved(floor=floor)

    plan = first_plan(resume_from=saved)

    assert (plan.saved_agent, plan.deps.adopt, plan.stale_name) == (saved.checkpoint.agent, floor, SAVED_NAME)


def test_a_declined_resume_still_frees_the_saved_name():
    walk = walk_parts(**missing(GONE_BRANCH))

    walk.controller.walk_subtask(a_command(resume_from=a_saved(floor=Adoption("plan", 0, "run-0", 2))))

    plan = walk.engine.plans[0]
    assert (plan.saved_agent, plan.deps.adopt, plan.stale_name) == (None, None, SAVED_NAME)


def test_a_resume_names_the_new_agent_and_frees_the_saved_name():
    plan = first_plan(resume_from=a_saved())

    assert (plan.agent_name, plan.stale_name) == ("run-1:card-1", SAVED_NAME)


def warned_by_both(plan: WalkPlan) -> SubtaskSummary:
    """A summary carrying one warning of the engine's, after the agent runner collected one of its own."""
    plan.deps.agent_runner.warnings.append("from the runner")
    return SubtaskSummary(warnings=["from the walk"])


def test_the_summary_carries_the_agent_runners_warnings_after_the_walks():
    walk = walk_parts(engine=FakeSubtaskEngine(warned_by_both))

    result = walk.controller.walk_subtask(a_command())

    assert result == SubtaskWalked(SubtaskSummary(warnings=["from the walk", "from the runner"]))


def test_the_integrate_workflow_is_walked_by_name():
    plan = first_plan(workflow="integrate", card=None)

    assert (plan.deps.workflow.name, "spec_path" in plan.binding) == ("integrate", False)


UNCHECKED_KEYS = ["card", "card_details", "parent_story_details", "branch", "base", "base_branch", "worktree", "repo_dir",
                  "commands", "merge_tip", "plan_path", "spec_path", "repo_documents"]


def test_a_walk_without_a_checker_binds_what_it_bound():
    plan = first_plan(extra_context={"merge_tip": "abc"})

    assert list(plan.binding) == UNCHECKED_KEYS
    assert ("checks" in plan.binding, "protected" in plan.binding) == (False, False)


REPAIR_REFUSED = "the repair workflow needs a checker, and the walk was given none"
SUBTASK_KEYS = UNCHECKED_KEYS[:9]


def test_a_checked_walk_binds_the_checker_commands_and_the_protected_paths_last():
    plan = first_plan(extra_context={"merge_tip": "abc"},
                      checks=CheckSettings(("chk a",), protected=("architecture/", "unlit.toml")))

    assert list(plan.binding) == [*UNCHECKED_KEYS, "checks", "protected"]
    assert (plan.binding["checks"], plan.binding["protected"]) == (["chk a"], ["unlit.toml", "architecture"])


def test_the_checker_wins_over_extra_context_keys_of_its_names():
    plan = first_plan(extra_context={"checks": "x", "protected": "y"}, checks=CheckSettings(("chk a",)))

    assert list(plan.binding) == [*SUBTASK_KEYS, "plan_path", "spec_path", "repo_documents", "checks", "protected"]
    assert (plan.binding["checks"], plan.binding["protected"]) == (["chk a"], ["unlit.toml"])


def test_without_a_checker_extra_keys_named_checks_and_protected_stay_as_given():
    plan = first_plan(extra_context={"checks": "x", "protected": "y"})

    assert list(plan.binding) == [*SUBTASK_KEYS, "checks", "protected", "plan_path", "spec_path", "repo_documents"]
    assert (plan.binding["checks"], plan.binding["protected"]) == ("x", "y")


def test_a_checked_task_walks_the_capped_workflow():
    workflows = declared().service

    capped = first_plan(checks=CheckSettings(("chk",), max_fixes=3)).deps.workflow
    unchecked = first_plan().deps.workflow

    assert (capped.name, capped.digest()) == ("task", workflows.task(3).digest())
    assert (unchecked.name, unchecked.digest()) == ("task", workflows.task().digest())
    assert capped.digest() != unchecked.digest()


def test_an_integrate_walk_with_a_checker_is_still_integrate():
    plan = first_plan(workflow="integrate", card=None, checks=CheckSettings(("chk a",)))

    assert (plan.deps.workflow.name, plan.deps.workflow.digest()) == ("integrate", declared().service.integrate().digest())
    assert list(plan.binding)[-2:] == ["checks", "protected"]
    assert (plan.binding["checks"], plan.binding["protected"]) == (["chk a"], ["unlit.toml"])


def test_a_checked_repair_walks_the_capped_repair_workflow():
    plan = first_plan(workflow="repair", checks=CheckSettings(("chk",), max_fixes=3))

    assert (plan.deps.workflow.name, plan.deps.workflow.digest()) == ("repair", declared().service.repair(3).digest())


def test_repair_without_a_checker_is_refused_before_anything_runs():
    walk = walk_parts()

    result = walk.controller.walk_subtask(a_command(workflow="repair", extra_context={"worktree": "/x"}))

    assert (result, walk.engine.plans, walk.git.calls, walk.built) == (WalkRefused(None, REPAIR_REFUSED), [], [], [])


def test_a_refused_protected_entry_raises_before_the_engine():
    walk = walk_parts()

    with pytest.raises(ValueError, match="a protected path must be a relative path inside the repository"):
        walk.controller.walk_subtask(a_command(checks=CheckSettings(("chk",), protected=("../out",))))

    assert (walk.engine.plans, walk.built) == ([], [])
