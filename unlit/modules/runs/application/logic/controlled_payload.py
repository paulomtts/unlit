from collections.abc import Sequence
from typing import Any

from unlit.kernel.logic.canceled import CANCELED
from unlit.kernel.stop import Command
from unlit.modules.runs.application.logic.lane_rows import escalation_row, stopped_row
from unlit.modules.runs.domain.lane import LaneOutcome


def controlled_payload(
    run_id: str,
    command: Command,
    outcomes: Sequence[LaneOutcome],
    warnings: list[str],
) -> dict[str, Any]:
    """The result of a run a `pause` or `cancel` ended, outcomes in wave order; a new dict.

    Keys in order: `paused` (on a pause) or `canceled` (on a cancel), `True`; `run_id`; `stopped` (the `stopped_row` of
    every stopped outcome, in order); `completed` (every outcome's completed subtasks, whatever its kind, in order);
    `pending` (the story of every pending outcome, in order); `warnings` (the list given, the same object). A pause
    adds `resume`, `unlit resume <run_id>`, and nothing else. A cancel adds `escalations` only when an outcome
    escalated: the primary's `escalation_row` first (the first outcome marked `primary`, else the first escalated
    one), then every other escalated outcome's, in order. There is never an `escalated` or `failed_phase` key.
    """
    payload: dict[str, Any] = {
        "paused" if command == "pause" else CANCELED: True,
        "run_id": run_id,
        "stopped": [stopped_row(outcome) for outcome in outcomes if outcome.kind == "stopped"],
        "completed": [subtask for outcome in outcomes for subtask in outcome.completed],
        "pending": [outcome.story for outcome in outcomes if outcome.kind == "pending"],
        "warnings": warnings,
    }
    if command == "pause":
        payload["resume"] = f"unlit resume {run_id}"
        return payload
    escalations = [outcome for outcome in outcomes if outcome.kind == "escalated"]
    if escalations:
        primary = next((outcome for outcome in escalations if outcome.primary), escalations[0])
        payload["escalations"] = [escalation_row(primary)] + [
            escalation_row(outcome) for outcome in escalations if outcome is not primary
        ]
    return payload
