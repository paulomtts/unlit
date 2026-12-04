from collections.abc import Sequence
from typing import Any

from unlit.modules.runs.application.logic.lane_rows import escalation_row, stopped_row
from unlit.modules.runs.domain.lane import LaneOutcome


def escalated_payload(
    run_id: str,
    primary_story: str | None,
    outcomes: Sequence[LaneOutcome],
    warnings: list[str],
) -> dict[str, Any]:
    """The result of a run a lane escalated, outcomes in wave order holding at least one escalated outcome; a new dict.

    The primary is the first escalated outcome whose story is `primary_story` when `primary_story` is not `None`;
    otherwise, or when none matches, the first escalated outcome. Keys in order: `escalated` (`True`), `run_id`, the
    primary's `level`, `story`, `subtask`, `failed_phase` and `detail`, then `warnings` (the list given, the same
    object). Then, each only when its list is not empty: `also_escalated` (the `escalation_row` of every other escalated
    outcome, in order), `stopped` (the `stopped_row` of every stopped outcome, in order) and `completed` (the completed
    subtasks of the stopped outcomes only, in order). With no escalated outcome it raises `IndexError`.
    """
    escalations = [outcome for outcome in outcomes if outcome.kind == "escalated"]
    named = [outcome for outcome in escalations if primary_story is not None and outcome.story == primary_story]
    primary = (named or escalations)[0]
    payload: dict[str, Any] = {
        "escalated": True,
        "run_id": run_id,
        "level": primary.level,
        "story": primary.story,
        "subtask": primary.subtask,
        "failed_phase": primary.failed_phase,
        "detail": primary.detail,
        "warnings": warnings,
    }
    also = [escalation_row(outcome) for outcome in escalations if outcome is not primary]
    stopped = [stopped_row(outcome) for outcome in outcomes if outcome.kind == "stopped"]
    completed = [subtask for outcome in outcomes if outcome.kind == "stopped" for subtask in outcome.completed]
    if also:
        payload["also_escalated"] = also
    if stopped:
        payload["stopped"] = stopped
    if completed:
        payload["completed"] = completed
    return payload
