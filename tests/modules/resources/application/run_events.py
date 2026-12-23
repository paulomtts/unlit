"""The run database of the wired app, written as raw rows for the resources use case to read."""
import json
import sqlite3
from collections.abc import Mapping, Sequence
from pathlib import Path

from tests.fakes.edges import DATA
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import ShowResources

RUNS_DB: Path = DATA / "unlit" / "runs.db"
"""The run database of `wired_app()`."""


def write_step_costs(resources: ResourcesController, events: Sequence[tuple[int, str, Mapping[str, object]]]) -> None:
    """Append to `RUNS_DB`'s `events` one `step_cost` row per `(project_id, run_id, payload)`, in the order given: the
    payload as JSON text, one `run_seq` above that run's highest, `ts` `2026-01-01T00:00:00Z`, `schema` 1, `source`
    `live`. `RUNS_DB` and its folder are made when missing, and one `show` of `resources`, which must be governed,
    lets the real store give the file its schema first."""
    RUNS_DB.parent.mkdir(parents=True, exist_ok=True)
    RUNS_DB.touch()
    resources.show(ShowResources())
    connection = sqlite3.connect(RUNS_DB)
    try:
        for project_id, run_id, payload in events:
            connection.execute(
                "INSERT INTO events (project_id, run_id, run_seq, ts, kind, schema, payload, source)"
                " SELECT ?, ?, COALESCE(MAX(run_seq), 0) + 1, '2026-01-01T00:00:00Z', 'step_cost', 1, ?, 'live'"
                " FROM events WHERE run_id = ?",
                (project_id, run_id, json.dumps(payload), run_id),
            )
        connection.commit()
    finally:
        connection.close()


def newer_runs_db() -> None:
    """Make `RUNS_DB` and its folder, marked as written by a newer `unlit` (`PRAGMA user_version = 1000`), so the
    real store refuses every read."""
    RUNS_DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(RUNS_DB)
    try:
        connection.execute("PRAGMA user_version = 1000")
        connection.commit()
    finally:
        connection.close()
