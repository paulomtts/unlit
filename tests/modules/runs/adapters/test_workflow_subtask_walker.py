"""Unit: `WorkflowSubtaskWalker` sends one `WalkSubtask` per walk to `workflow` and translates its answer. Every walk
records into `RunPlace(run.id, folder)` and runs its agents with `run.config`'s launcher, its harness map as `workflow`'s
`HarnessAssignment`, its timeouts and its limit wait; the story, the subtask, the repository, the commands, the extra
context and the stop go through as given. A `task` and a `repair` walk carry the run's checker, its commands and its
protected paths as tuples in the order given, and the run's flow; with no checker the walk carries `()`, `2` and `()`, and
an `integrate` walk carries `()`, `2`, `()` and no flow. A `task` walk carries its card and its story as `workflow`'s
`Card`; the other walks carry none. A checkpoint arrives as a `SavedCheckpoint`, its floor as an `Adoption` or `None`;
`None`, and on an `integrate` walk anything that is not a checkpoint, starts at the first phase; a checkpoint with no
saved time raises `ValueError` before anything is sent. A walked subtask answers the full `SubtaskDrive` on `task` and
the `WalkEnd` on `integrate` and `repair`; a refusal raises `SubtaskWalkError`, a busy journal `RecordsRefusedError` of
kind `StoreBusyError` and a mismatched checkpoint `CheckpointMismatchError`, each with the workflow's message, one command
sent."""
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.adapters.workflow_subtask_walker import WorkflowSubtaskWalker
from unlit.modules.runs.contract import Card, CheckConfig, HarnessAssignment, Run, RunConfig, SubtaskRun
from unlit.modules.runs.domain.errors import CheckpointMismatchError, RecordsRefusedError, SubtaskWalkError
from unlit.modules.runs.domain.resume import CheckpointFloor, RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    CheckpointMismatched,
    CheckpointRecord,
    RunPlace,
    SavedCheckpoint,
    SubtaskSummary,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.contract import Card as WorkflowCard
from unlit.modules.workflow.contract import HarnessAssignment as WorkflowHarness

WALKS = ("task", "integrate", "repair")
CHECKED_WALKS = ("task", "repair")

REPO = Path("/repo")
FOLDER = Path("/runs/r1")
RUN_ID = "20261208T090000Z-c3c3c3c3"
EARLIER_RUN = "20261207T090000Z-a1a1a1a1"
STORY, CARD = "story-1", "card-1"
COMMANDS = ("pytest -q",)
EXTRA = {"check": {"clean": False}}
STOP = StopSignal()
SUBTASK = SubtaskRun(card_id=CARD, branch="m6/card-1", base_branch="main", worktree_path=Path("/wt/card-1"))

SUBTASK_CARD = Card(
    id=CARD, title="Do it", status="todo", parent_id=STORY, description="the subtask", blocked_by=["card-0"],
    created_at="2026-12-08T09:00:00Z",
)
STORY_CARD = Card(
    id=STORY, title="Story", status="in_progress", parent_id="milestone-1", description="the story",
    blocked_by=["story-0"], created_at="2026-12-07T09:00:00Z",
)
WORKFLOW_SUBTASK_CARD = WorkflowCard(
    id=CARD, title="Do it", status="todo", parent_id=STORY, description="the subtask", blocked_by=["card-0"],
    created_at="2026-12-08T09:00:00Z",
)
WORKFLOW_STORY_CARD = WorkflowCard(
    id=STORY, title="Story", status="in_progress", parent_id="milestone-1", description="the story",
    blocked_by=["story-0"], created_at="2026-12-07T09:00:00Z",
)

FLOW = {"prompts": {"plan": "plan.md"}}
CONFIG = RunConfig(
    launcher="bwrap",
    harness_map={
        "planner": HarnessAssignment(harness="claude", model="opus"),
        "implementer": HarnessAssignment(harness="codex", model="gpt"),
    },
    harness_timeout=600.0,
    harness_timeouts={"plan": 900.0},
    max_limit_wait_hours=1.5,
    check=CheckConfig(commands=["ruff check", "pytest -q"], max_fixes=3, protected=["docs"]),
    task_edits=FLOW,
)
RUN = Run(id=RUN_ID, workflow="task", repo_dir=REPO, base_branch="main", branch_prefix="m6", config=CONFIG)
UNCHECKED_RUN = Run(id=RUN_ID, workflow="task", repo_dir=REPO, base_branch="main", branch_prefix="m6", config=RunConfig())
AGENTS = AgentSettings(
    "bwrap",
    {"planner": WorkflowHarness(harness="claude", model="opus"), "implementer": WorkflowHarness(harness="codex", model="gpt")},
    600.0,
    {"plan": 900.0},
    1.5,
)

SUMMARY = SubtaskSummary(
    status="stopped", results={"plan": {"ok": True}, "implement": {"files": 2}}, skipped=["review"],
    warnings=["slow harness"], failed_phase="implement", detail="stopped on request", before_phase="verify",
    resumed_at="plan",
)
WALKED = SubtaskWalked(SUMMARY)
DRIVE = SubtaskDrive(
    status="stopped", failed_phase="implement", detail="stopped on request", before_phase="verify", resumed_at="plan",
    results={"plan": {"ok": True}, "implement": {"files": 2}}, warnings=("slow harness",), skipped=("review",),
)
END = WalkEnd("stopped", "implement", "stopped on request")

SAVED_AT = datetime(2026, 12, 8, 9, 30, tzinfo=UTC)
CHECKPOINT = RunCheckpoint(
    EARLIER_RUN, CARD, 4, "task", "d1", "parked", MappingProxyType({"loop": 1}), SAVED_AT,
    CheckpointFloor("implement", 1, EARLIER_RUN, 2),
)


class _Answering:
    def __init__(self, result: WalkSubtaskResult) -> None:
        self.result = result
        self.asked: list[WalkSubtask] = []

    def walk_subtask(self, cmd: WalkSubtask) -> WalkSubtaskResult:
        self.asked.append(cmd)
        return self.result


def _walk(workflow: _Answering, name: str, run: Run = RUN, resume_from: object = None) -> object:
    walker = WorkflowSubtaskWalker(workflow, run, FOLDER)
    if name == "task":
        return walker.walk_task(
            story_id=STORY, subtask=SUBTASK, repo_dir=REPO, commands=COMMANDS, card=SUBTASK_CARD,
            parent_story=STORY_CARD, extra_context=EXTRA, stop=STOP, resume_from=resume_from,
        )
    walk = walker.walk_integrate if name == "integrate" else walker.walk_repair
    return walk(
        story_id=STORY, subtask=SUBTASK, repo_dir=REPO, commands=COMMANDS, extra_context=EXTRA, stop=STOP,
        resume_from=resume_from,
    )


def _asked(name: str, run: Run = RUN, resume_from: object = None) -> list[WalkSubtask]:
    workflow = _Answering(WALKED)
    _walk(workflow, name, run, resume_from)
    return workflow.asked


def _raised(excinfo: pytest.ExceptionInfo[Exception]) -> tuple[type, str, dict[str, object]]:
    return type(excinfo.value), str(excinfo.value), vars(excinfo.value)


@pytest.mark.parametrize("name, expected", [
    ("task", DRIVE),
    ("integrate", END),
    ("repair", END),
])
def test_a_walked_subtask_ends_as_the_port_says(name, expected):
    workflow = _Answering(WALKED)

    answer = _walk(workflow, name)

    assert (answer, len(workflow.asked)) == (expected, 1)


def test_a_task_walk_answers_its_own_results_warnings_and_skipped_phases():
    answer = _walk(_Answering(WALKED), "task")

    assert (type(answer.results), type(answer.warnings), type(answer.skipped)) == (dict, tuple, tuple)
    assert answer.results is not SUMMARY.results


@pytest.mark.parametrize("name", WALKS)
@pytest.mark.parametrize("result, error", [
    (WalkRefused("plan", "no such phase"), (SubtaskWalkError, "no such phase", {})),
    (
        WalkBusy("journal gave up"),
        (RecordsRefusedError, "StoreBusyError: journal gave up", {"kind": "StoreBusyError", "message": "journal gave up"}),
    ),
    (CheckpointMismatched("digest moved"), (CheckpointMismatchError, "digest moved", {})),
])
def test_a_refusal_busy_store_or_mismatch_raises_its_error(name, result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        _walk(workflow, name)

    assert (_raised(excinfo), len(workflow.asked)) == (error, 1)


@pytest.mark.parametrize("name", WALKS)
def test_each_walk_sends_the_run_place_and_agent_settings(name):
    [cmd] = _asked(name)

    assert (cmd.workflow, cmd.run, cmd.agents) == (name, RunPlace(RUN_ID, FOLDER), AGENTS)
    assert [type(each) for each in cmd.agents.harness_map.values()] == [WorkflowHarness, WorkflowHarness]
    assert cmd.agents.harness_timeouts is not CONFIG.harness_timeouts
    assert (cmd.story_id, cmd.repo_dir, cmd.commands) == (STORY, REPO, COMMANDS)
    assert (cmd.subtask is SUBTASK, cmd.extra_context is EXTRA, cmd.stop is STOP) == (True, True, True)


@pytest.mark.parametrize("name", CHECKED_WALKS)
def test_task_and_repair_carry_the_checker_and_the_flow(name):
    [cmd] = _asked(name)

    assert (cmd.check_commands, cmd.max_fixes, cmd.protected, cmd.task_edits) == (("ruff check", "pytest -q"), 3, ("docs",), FLOW)


def test_an_integrate_walk_carries_no_checker_and_no_flow():
    [cmd] = _asked("integrate")

    assert (cmd.check_commands, cmd.max_fixes, cmd.protected, cmd.task_edits) == ((), 2, (), None)


@pytest.mark.parametrize("name", CHECKED_WALKS)
def test_a_run_with_no_checker_sends_no_check_command(name):
    [cmd] = _asked(name, UNCHECKED_RUN)

    assert (cmd.check_commands, cmd.max_fixes, cmd.protected) == ((), 2, ())


def test_the_card_and_the_parent_story_arrive_as_workflow_cards():
    [cmd] = _asked("task")

    assert (type(cmd.card), type(cmd.parent_story)) == (WorkflowCard, WorkflowCard)
    assert (cmd.card, cmd.parent_story) == (WORKFLOW_SUBTASK_CARD, WORKFLOW_STORY_CARD)


@pytest.mark.parametrize("name", ["integrate", "repair"])
def test_an_integrate_or_repair_walk_carries_no_card(name):
    [cmd] = _asked(name)

    assert (cmd.card, cmd.parent_story) == (None, None)


@pytest.mark.parametrize("name", WALKS)
@pytest.mark.parametrize("checkpoint, adoption", [
    (CHECKPOINT, Adoption("implement", 1, EARLIER_RUN, 2)),
    (replace(CHECKPOINT, floor=None), None),
])
def test_a_checkpoint_arrives_as_a_saved_checkpoint(name, checkpoint, adoption):
    [cmd] = _asked(name, resume_from=checkpoint)

    record = CheckpointRecord("task", "d1", "parked", {"loop": 1}, SAVED_AT, adoption)
    assert cmd.resume_from == SavedCheckpoint(EARLIER_RUN, CARD, 4, record)
    assert type(cmd.resume_from.checkpoint.agent) is dict


@pytest.mark.parametrize("name", WALKS)
def test_a_checkpoint_with_no_saved_time_is_refused_before_anything_is_sent(name):
    workflow = _Answering(WALKED)

    with pytest.raises(ValueError, match="carries no saved time") as excinfo:
        _walk(workflow, name, resume_from=replace(CHECKPOINT, saved_at=None))

    message = "checkpoint card-1#4 carries no saved time to continue from"
    assert (type(excinfo.value), str(excinfo.value), workflow.asked) == (ValueError, message, [])


@pytest.mark.parametrize("name, resume_from", [
    ("task", None),
    ("integrate", None),
    ("repair", None),
    ("integrate", "not a checkpoint"),
])
def test_no_checkpoint_starts_at_the_first_phase(name, resume_from):
    [cmd] = _asked(name, resume_from=resume_from)

    assert cmd.resume_from is None
