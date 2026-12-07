from collections.abc import Sequence
from typing import Any

from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.models import Attempt, PhaseRun, SubtaskRun
from unlit.modules.runs.domain.steps import SubtaskDrive


def task_resume_payload(
    *,
    run_id: str,
    story_id: str,
    subtask: SubtaskRun,
    status: str,
    drive: SubtaskDrive,
    warnings: Sequence[str],
    discarded: Sequence[tuple[PhaseRun, Attempt]],
    took_over: LeaseHolder | None,
) -> dict[str, Any]:
    """The payload of a resumed `task` run, keys in this order: `run_id`, `card_id` (the subtask's), `story_id`,
    `branch` and `base_branch` (the subtask row's), `worktree` (the subtask's worktree as text, `None` when it has
    none), `status`, `failed_phase` and `detail` (the drive's), `skipped` (a list of the drive's), `warnings` (a new
    list), `resumed_from` (the phase the drive continued at, `None` when it started over), `discarded_attempts` (each
    `{"phase", "n"}` of `discarded`, in order); then, only when `took_over` is given, `took_over`: its `pid`, `host` and
    `heartbeat_at` as `isoformat()`."""
    payload: dict[str, Any] = {
        "run_id": run_id,
        "card_id": subtask.card_id,
        "story_id": story_id,
        "branch": subtask.branch,
        "base_branch": subtask.base_branch,
        "worktree": None if subtask.worktree_path is None else str(subtask.worktree_path),
        "status": status,
        "failed_phase": drive.failed_phase,
        "detail": drive.detail,
        "skipped": list(drive.skipped),
        "warnings": list(warnings),
        "resumed_from": drive.resumed_at,
        "discarded_attempts": [{"phase": phase.name, "n": attempt.n} for phase, attempt in discarded],
    }
    if took_over is not None:
        payload["took_over"] = {
            "pid": took_over.pid,
            "host": took_over.host,
            "heartbeat_at": took_over.heartbeat_at.isoformat(),
        }
    return payload
