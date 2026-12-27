from dataclasses import dataclass
from typing import Literal

from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import WalkStatus

LaneKind = Literal[WalkStatus, "pending"]
"""How one story's lane ended: finished, escalated, stopped (parked by a stop, or saw it before a subtask), or never
started."""


@dataclass(frozen=True)
class LaneOutcome:
    """What one story's lane did.

    `subtask` is the subtask that escalated or that the lane stopped before. `failed_phase` and `detail` describe an
    escalation, `before_phase` a stop. `completed` and `warnings` are this lane's own, in the order they arrived.
    `story` and `level` are `None` only for an error no lane raised, which is tied to no story. `primary` marks the
    escalation that leads the run's result. `base` is the merged base this lane built, or `None` when it built none.
    """

    kind: LaneKind
    story: str | None
    level: int | None
    subtask: str | None = None
    failed_phase: str | None = None
    detail: str | None = None
    before_phase: str | None = None
    completed: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    primary: bool = False
    base: RootPlan | None = None


class LaneEscalated(Exception):
    """A lane's escalation, raised so that no story depending on it starts.

    `outcome` is the outcome given, the same object. The message is `story <story> escalated at <subtask>: <detail>`.
    """

    def __init__(self, outcome: LaneOutcome) -> None:
        super().__init__(f"story {outcome.story} escalated at {outcome.subtask}: {outcome.detail}")
        self.outcome = outcome


class LaneStopped(Exception):
    """A lane that parked, or saw the stop before a subtask, raised so that no story depending on it starts.

    `outcome` is the outcome given, the same object. The message is `story <story> stopped before <subtask>`.
    """

    def __init__(self, outcome: LaneOutcome) -> None:
        super().__init__(f"story {outcome.story} stopped before {outcome.subtask}")
        self.outcome = outcome
