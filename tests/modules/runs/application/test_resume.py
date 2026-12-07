"""Use case: pick a stopped, escalated or killed run back up from its checkpoints."""

from collections.abc import Callable
from datetime import timedelta
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_isolation_probe import FakeIsolationProbe
from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    seed_misshapen_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A1_WORKTREE,
    MILESTONE_CLEAN,
    MILESTONE_RUN_ID,
    NOW,
    ROOT,
    TASK_DIGEST,
    TASK_PHASES,
    TASK_RUN_ID,
    A,
    Rig,
    a_milestone_resume_rig,
    a_recorded_task_run,
    a_task_checkpoint,
    a_task_resume_rig,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.contract import ResumeRefused, ResumeRun, RunFlagRefused, RunResumed
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import IsolationUnavailableError, RecordsRefusedError
from unlit.modules.runs.domain.steps import SubtaskDrive

FOLDER = Path("rel/repo")
BEAT = NOW - timedelta(seconds=5)
BUSY = "the store stayed busy"
REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"
DETAIL = "bwrap --ro-bind / / true: exit 1"
FRESH = "start a fresh run with `unlit run --card`"
TIMEOUT = "'--harness-timeout'"
TASK_TEXT = ", ".join(TASK_PHASES)
TASK_DONE = {
    "run_id": TASK_RUN_ID,
    "card_id": A1,
    "story_id": A,
    "branch": A1_BRANCH,
    "base_branch": "main",
    "worktree": str(A1_WORKTREE),
    "status": "done",
    "failed_phase": None,
    "detail": None,
    "skipped": [],
    "warnings": [],
    "resumed_from": "implement",
    "discarded_attempts": [],
}
C = a_plan_id(3)
MISSHAPEN_STORY = shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(3, "no subtask"))
MISSHAPEN_MILESTONE = shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(3, "unchained"))


def rigged(
    build: Callable[[], Rig] = a_task_resume_rig,
    drive: SubtaskDrive | None = None,
    probe: FakeIsolationProbe | None = None,
    failing: tuple[str, ...] = (),
    **records: Any,
) -> Rig:
    rig = build()
    for name, value in records.items():
        setattr(rig.records, name, value)
    if drive is not None:
        rig.driver.drives[A1] = drive
    if probe is not None:
        rig.isolation = probe
    rig.board.failing.update(failing)
    return rig


def a_resumed_misshapen_milestone() -> Rig:
    rig = a_milestone_resume_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 3, "unchained")
    return rig


def a_resumed_misshapen_story() -> Rig:
    rig = a_milestone_resume_rig(story_id=C)
    seed_misshapen_story(rig.board.board, MILESTONE, 3, "no subtask")
    return rig


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"drive": SubtaskDrive("done", resumed_at="implement")}, ResumeRun(TASK_RUN_ID, FOLDER),
                 RunResumed(TASK_DONE), id="task-done"),
    pytest.param({"build": a_milestone_resume_rig}, ResumeRun(MILESTONE_RUN_ID, FOLDER),
                 RunResumed({**MILESTONE_CLEAN, "resumed": True}), id="milestone"),
    pytest.param({"build": a_resumed_misshapen_milestone}, ResumeRun(MILESTONE_RUN_ID, FOLDER),
                 ResumeRefused("CardShapeError", MISSHAPEN_MILESTONE), id="misshapen-milestone"),
    pytest.param({"build": a_resumed_misshapen_story}, ResumeRun(MILESTONE_RUN_ID, FOLDER),
                 ResumeRefused("CardShapeError", MISSHAPEN_STORY), id="misshapen-story"),
    pytest.param(
        {"drive": SubtaskDrive("escalated", "review", "gave up")}, ResumeRun(TASK_RUN_ID, FOLDER),
        RunResumed({**TASK_DONE, "status": "escalated", "failed_phase": "review", "detail": "gave up",
                    "resumed_from": None}),
        id="escalated",
    ),
    pytest.param({"located": RecordsRefusedError("RepoDirError", REPO_DIR)}, ResumeRun(TASK_RUN_ID, FOLDER),
                 ResumeRefused("RepoDirError", REPO_DIR), id="repo-dir"),
    pytest.param(
        {}, ResumeRun("r-missing", FOLDER),
        ResumeRefused("UnknownRunError",
                      f"run 'r-missing' is not in the projection for {ROOT} (`unlit runs` lists the ones that are)"),
        id="unknown-run",
    ),
    pytest.param(
        {"runs": {TASK_RUN_ID: a_recorded_task_run(status="canceled")}}, ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("NotResumableError", f"run {TASK_RUN_ID} was canceled; start new work with `unlit run --milestone`"),
        id="canceled",
    ),
    pytest.param(
        {"leases": (LeaseHolder(run_id=TASK_RUN_ID, pid=41, host="h", heartbeat_at=BEAT),)},
        ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("RunIsLiveError", f"run {TASK_RUN_ID} is still running in pid 41 on h (heartbeat 5s ago); wait"
                                        f" for it to exit, or `unlit status {TASK_RUN_ID}`"),
        id="live",
    ),
    pytest.param(
        {"claims": (ClaimHolder(key=f"card:{A1}", run_id="other-run", pid=41, host="h", heartbeat_at=BEAT),)},
        ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("ClaimedError", f"card {A1} is being driven by run other-run (pid 41 on h, heartbeat 5s ago);"
                                      " wait for it, or `unlit pause other-run`"),
        id="claimed",
    ),
    pytest.param(
        {"checkpoints": (a_task_checkpoint(digest="old-digest"),)}, ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("CheckpointMismatchError", f"workflow changed since checkpoint: checkpoint #3 of card {A1} in run"
                                                 f" {TASK_RUN_ID!r} was saved under digest old-digest, but workflow"
                                                 f" 'task' now has digest {TASK_DIGEST}; {FRESH}"),
        id="checkpoint-mismatch",
    ),
    pytest.param(
        {"build": partial(a_task_resume_rig, launcher="bwrap"),
         "probe": FakeIsolationProbe({"bwrap": IsolationUnavailableError("bwrap", DETAIL)})},
        ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("IsolationUnavailableError",
                      f"isolation bwrap is unavailable: {DETAIL} — pass --isolation none to run without it"),
        id="isolation-unavailable",
    ),
    pytest.param({"failing": (A1,)}, ResumeRun(TASK_RUN_ID, FOLDER), ResumeRefused("BoardError", f"card {A1} is failing"),
                 id="board-error"),
    pytest.param({"hold_refusal": RecordsRefusedError("StoreBusyError", BUSY)}, ResumeRun(TASK_RUN_ID, FOLDER),
                 ResumeRefused("StoreBusyError", BUSY), id="store-busy"),
    pytest.param({}, ResumeRun(TASK_RUN_ID, FOLDER, harness_timeouts=("59",)),
                 RunFlagRefused(TIMEOUT, "'59': seconds must be from 60 to 86400 inclusive"), id="flag-refused-timeout"),
    pytest.param({}, ResumeRun(TASK_RUN_ID, FOLDER, verify_from_env=True, verify_json='["SECRET", 1]'),
                 RunFlagRefused("--verify-from-env", "UNLIT_VERIFY_JSON is not a JSON list of strings"),
                 id="flag-refused-from-env"),
    pytest.param({}, ResumeRun(TASK_RUN_ID, FOLDER, harness_timeouts=("resolve=600",)),
                 RunFlagRefused(TIMEOUT, f"run {TASK_RUN_ID} cannot dispatch phase 'resolve'; its agent phases are: {TASK_TEXT}"),
                 id="undispatchable-phase"),
    pytest.param(
        {"drive": SubtaskDrive("done", resumed_at="implement")},
        ResumeRun(TASK_RUN_ID, FOLDER, verify_from_env=True, verify_json='["uv run pytest"]'),
        RunResumed({**TASK_DONE, "warnings": ["verification: replaced in run record: []"]}),
        id="from-env-suite",
    ),
])
def test_resume(given, when, then):
    assert controller(rigged(**given)).resume(when) == then


def test_a_resume_locates_the_folder_as_given():
    rig = a_task_resume_rig()

    controller(rig).resume(ResumeRun(TASK_RUN_ID, FOLDER))

    assert rig.records.located_from == [FOLDER]


def test_a_flag_refusal_locates_nothing():
    rig = a_task_resume_rig()

    controller(rig).resume(ResumeRun(TASK_RUN_ID, FOLDER, harness_timeouts=("59",)))

    assert (rig.records.located_from, rig.journal) == ([], [])


def test_a_suite_from_the_environment_reaches_the_resumed_run():
    rig = rigged(drive=SubtaskDrive("done", resumed_at="implement"))

    controller(rig).resume(ResumeRun(TASK_RUN_ID, FOLDER, verify_from_env=True, verify_json='["uv run pytest"]'))

    assert rig.runs()[0].config.verify == ["uv run pytest"]


@pytest.mark.parametrize("build, then", [
    pytest.param(a_resumed_misshapen_milestone, ResumeRefused("CardShapeError", MISSHAPEN_MILESTONE),
                 id="a resumed run of a misshapen milestone records nothing and launches nothing"),
    pytest.param(a_resumed_misshapen_story, ResumeRefused("CardShapeError", MISSHAPEN_STORY),
                 id="a resumed run of a misshapen story records nothing and launches nothing"),
])
def test_a_misshapen_resume_records_nothing_and_launches_nothing(build, then):
    rig = build()

    answer = controller(rig).resume(ResumeRun(MILESTONE_RUN_ID, FOLDER))

    assert (answer, rig.journal, rig.outbox.calls, rig.records.runs[MILESTONE_RUN_ID].status) == (then, [], [], "escalated")
