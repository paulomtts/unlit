from collections.abc import Sequence
from typing import Any

from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def done_payload(
    run_id: str,
    levels: Sequence[Sequence[PlannedStory]],
    completed: list[str],
    tips: list[dict[str, str]],
    warnings: list[str],
) -> dict[str, Any]:
    """The report of a run whose lanes all finished clean; a new dict.

    Keys in order: `done` (`True`), `run_id`, `levels` (one `{"level": index, "stories": [story ids]}` per wave of
    `levels`, `index` counted from 0 in the order given, the stories in wave order), then `completed`, `tips` and
    `warnings`, each the list given, the same object. There is no `integrated` key.
    """
    return {
        "done": True,
        "run_id": run_id,
        "levels": [
            {"level": index, "stories": [planned.story.id for planned in level]}
            for index, level in enumerate(levels)
        ],
        "completed": completed,
        "tips": tips,
        "warnings": warnings,
    }
