from typing import Any

from unlit.modules.runs.domain.lane import LaneOutcome


def stopped_row(outcome: LaneOutcome) -> dict[str, Any]:
    """A stopped lane as every payload lists it: `story`, `subtask` (the subtask it stopped at) and `before_phase` (the
    phase it parked before, `None` when it stopped between subtasks), in that order. `kind` is not read."""
    return {
        "story": outcome.story,
        "subtask": outcome.subtask,
        "before_phase": outcome.before_phase,
    }


def escalation_row(outcome: LaneOutcome) -> dict[str, Any]:
    """An escalated lane as `also_escalated` and `escalations` list it: `level`, `story`, `subtask`, `failed_phase` and
    `detail`, in that order. `kind` is not read."""
    return {
        "level": outcome.level,
        "story": outcome.story,
        "subtask": outcome.subtask,
        "failed_phase": outcome.failed_phase,
        "detail": outcome.detail,
    }
