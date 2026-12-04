from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.modules.runs.builders import a_phase_run, a_subtask_run, an_attempt
from unlit.modules.runs.application.logic.task_resume_payload import task_resume_payload
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.steps import SubtaskDrive

WORKTREE = Path("/w/repo/.worktrees/m1-task-card-1")
SUBTASK = a_subtask_run("card-1", "stopped").model_copy(update={"worktree_path": WORKTREE})
DRIVE = SubtaskDrive("escalated", failed_phase="review", detail="gave up", resumed_at="implement", skipped=("plan",))
DEAD = LeaseHolder(run_id="r1", pid=7, host="old", heartbeat_at=datetime(2026, 9, 30, 7, 50, tzinfo=UTC))
ORPHANS = [(a_phase_run("plan"), an_attempt(1, "started")), (a_phase_run("implement"), an_attempt(2, "started"))]
BASE = {
    "run_id": "r1",
    "card_id": "card-1",
    "story_id": "story-1",
    "branch": "m1/task-card-1",
    "base_branch": "main",
    "worktree": str(WORKTREE),
    "status": "escalated",
    "failed_phase": "review",
    "detail": "gave up",
    "skipped": ["plan"],
    "warnings": ["w1"],
    "resumed_from": "implement",
    "discarded_attempts": [],
}


def payload(**given: Any) -> dict[str, Any]:
    arguments: dict[str, Any] = {
        "run_id": "r1", "story_id": "story-1", "subtask": SUBTASK, "status": "escalated", "drive": DRIVE,
        "warnings": ["w1"], "discarded": [], "took_over": None,
    }
    arguments.update(given)
    return task_resume_payload(**arguments)


@pytest.mark.parametrize("given, answer", [
    pytest.param({}, BASE, id="keys-in-order"),
    pytest.param({"subtask": a_subtask_run("card-1", "stopped")}, {**BASE, "worktree": None}, id="no-worktree"),
    pytest.param({"drive": SubtaskDrive("escalated", failed_phase="review", detail="gave up", skipped=("plan",))},
                 {**BASE, "resumed_from": None}, id="declined"),
    pytest.param({"discarded": ORPHANS},
                 {**BASE, "discarded_attempts": [{"phase": "plan", "n": 1}, {"phase": "implement", "n": 2}]},
                 id="discarded"),
    pytest.param({"took_over": DEAD},
                 {**BASE, "took_over": {"pid": 7, "host": "old", "heartbeat_at": "2026-09-30T07:50:00+00:00"}},
                 id="took-over"),
])
def test_the_payload_reports_the_resume(given, answer):
    result = payload(**given)

    assert (result, list(result)) == (answer, list(answer))


def test_the_payload_s_lists_are_new():
    warnings = ["w1"]

    result = payload(warnings=warnings)
    warnings.append("w2")

    assert (result["warnings"], result["skipped"]) == (["w1"], ["plan"])
