from collections.abc import Mapping
from typing import Any, Protocol


class StepCostsReader(Protocol):
    def newest(self, kind: str, limit: int) -> list[Mapping[str, Any]]:
        """The decoded payloads of the newest `limit` `step_cost` events whose payload is a JSON object whose `class` is
        `kind`, of every run and every project, newest first. A payload that is not a JSON object is never returned
        and raises nothing; an event of another kind is never returned. No database yet reads as none and creates
        nothing. Writes nothing. `limit` is used as given.

        A busy store raises `StoreBusyError`, another read error `StoreReadError`, a newer schema `StoreSchemaError`.
        """
        ...
