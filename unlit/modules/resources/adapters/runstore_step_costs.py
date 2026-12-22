from typing import Protocol

from unlit.modules.resources.domain.limits import COST_WINDOW, SlotKind, StepUse
from unlit.modules.runstore.contract import ShowStepCosts, ShowStepCostsResult, StepCostsRefused, StepCostsShown


class _Runstore(Protocol):
    def show_step_costs(self, cmd: ShowStepCosts) -> ShowStepCostsResult: ...


class RunstoreStepCosts:
    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def recent(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_WINDOW` step costs of the class `kind` that `runstore` shows, newest first, as `StepUse`
        values; `()` when it refuses."""
        match self._runstore.show_step_costs(ShowStepCosts(kind, COST_WINDOW)):
            case StepCostsShown(costs):
                return tuple(StepUse(cost.wall_seconds, cost.cpu_seconds, cost.peak_rss_kb) for cost in costs)
            case StepCostsRefused():
                return ()
