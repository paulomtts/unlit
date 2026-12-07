from typing import Any

from unlit.modules.runs.domain.integration import IntegrateEscalation


def integrate_escalated_payload(run_id: str, outcome: IntegrateEscalation, warnings: list[str]) -> dict[str, Any]:
    """The report of a milestone run whose Integrate escalated; a new dict.

    Keys in order: `escalated` (`True`), `phase` (`outcome.phase`), `story` (`None` for a final-verification
    failure), `files` (a new list), `detail`, `run_id`, then `warnings`, the list given, the same object. There is no
    `failed_phase` key, which is what marks the report as an Integrate failure.
    """
    return {
        "escalated": True,
        "phase": outcome.phase,
        "story": outcome.story,
        "files": list(outcome.files),
        "detail": outcome.detail,
        "run_id": run_id,
        "warnings": warnings,
    }
