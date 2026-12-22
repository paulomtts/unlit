import json
from collections.abc import Mapping
from typing import Any

from unlit.modules.runstore.adapters.runs_database import RunsDatabase

NEWEST_STEP_COSTS = (
    "SELECT payload FROM events"
    " WHERE kind = 'step_cost'"
    " AND CASE WHEN json_valid(payload) THEN json_type(payload) = 'object' AND json_extract(payload, '$.class') = :kind END"
    " ORDER BY seq DESC LIMIT :limit"
)
"""The newest `:limit` payload texts of the `step_cost` events whose payload is a valid JSON object whose `class` is
`:kind`, highest `seq` first; served by the index `events_kind_seq`."""


class DbStepCostsReader:
    """The step costs of the run database, read through `database.reading()`: one connection, one snapshot, closed on
    every path. Nothing is written; with no database file nothing is created and nothing is read."""

    def __init__(self, database: RunsDatabase) -> None:
        self._database = database

    def newest(self, kind: str, limit: int) -> list[Mapping[str, Any]]:
        """The decoded payloads `NEWEST_STEP_COSTS` selects for `kind` and `limit`, newest first. Raises as
        `RunsDatabase.reading()` does."""
        with self._database.reading() as connection:
            texts = [row["payload"] for row in connection.execute(NEWEST_STEP_COSTS, {"kind": kind, "limit": limit})]
        return [json.loads(text) for text in texts]
