from typing import Protocol

from unlit.modules.resources.domain.limits import COST_LONG_WINDOW, COST_WINDOW, SlotKind, StepUse
from unlit.modules.runstore.contract import ShowStepCosts, ShowStepCostsResult, StepCostsRefused, StepCostsShown


class _Runstore(Protocol):
    def show_step_costs(self, cmd: ShowStepCosts) -> ShowStepCostsResult: ...


class RunstoreStepCosts:
    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def recent(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_WINDOW` step costs of the class `kind` that `runstore` shows, newest first, as `StepUse`
        values; `()` when it refuses."""
        return self._newest(kind, COST_WINDOW)

    def settled(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_LONG_WINDOW` step costs of the class `kind` that `runstore` shows, newest first, as
        `StepUse` values; all of them when fewer are recorded; `()` when it refuses."""
        return self._newest(kind, COST_LONG_WINDOW)

    def _newest(self, kind: SlotKind, limit: int) -> tuple[StepUse, ...]:
        match self._runstore.show_step_costs(ShowStepCosts(kind, limit)):
            case StepCostsShown(costs):
                return tuple(StepUse(cost.wall_seconds, cost.cpu_seconds, cost.peak_rss_kb) for cost in costs)
            case StepCostsRefused():
                return ()
