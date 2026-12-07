from collections.abc import Sequence
from typing import Any

from unlit.modules.runs.domain.lane import LaneOutcome


def bases_payload(outcomes: Sequence[LaneOutcome]) -> list[dict[str, Any]]:
    """Every merged base a lane built, in the order of `outcomes`: `story`, `branch` (the base's branch) and `blockers`
    (the base's blockers, in the order their tips were merged). An outcome with no base adds nothing, whatever its
    kind."""
    return [
        {
            "story": outcome.story,
            "branch": outcome.base.branch,
            "blockers": list(outcome.base.blockers),
        }
        for outcome in outcomes
        if outcome.base is not None
    ]


def with_bases(payload: dict[str, Any], built: list[dict[str, Any]]) -> dict[str, Any]:
    """`payload` itself, with `bases` set to `built` only when `built` is not empty."""
    if built:
        payload["bases"] = built
    return payload
