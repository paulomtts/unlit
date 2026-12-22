from unlit.modules.runstore.application.ports.step_costs_reader import StepCostsReader
from unlit.modules.runstore.domain.errors import RefusedValueError
from unlit.modules.runstore.domain.published import StepCostEntry


class StepCostsService:
    def __init__(self, reader: StepCostsReader) -> None:
        self._reader = reader

    def show(self, kind: str, limit: int) -> tuple[StepCostEntry, ...]:
        """The entries of the newest `limit` step costs of class `kind` on the machine, newest first, each payload that
        is not a cost (`StepCostEntry.from_payload`) dropped, so there may be fewer than `limit`.

        A `limit` below 1 or above 500 raises `RefusedValueError("ValueError", ...)` naming it, before anything is
        read. The reader's errors propagate.
        """
        if not 1 <= limit <= 500:
            raise RefusedValueError("ValueError", f"limit {limit} is outside 1 to 500: the newest step costs are read 1 to 500 at a time")
        entries = (StepCostEntry.from_payload(kind, payload) for payload in self._reader.newest(kind, limit))
        return tuple(entry for entry in entries if entry is not None)
