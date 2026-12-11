"""Use case: read a run as its events last recorded it."""
import json
import sqlite3

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RUNS_DB, RecordedRunSeed, controller
from unlit.modules.runstore.contract import ReadRecordedRun, RecordedUnreadable, RunRecorded

WHEN = ReadRecordedRun("r1")
SHOWN = ("id", "status", "repo_dir", "workflow", "stories")
STATUS_REFUSED = (
    "ValidationError: 1 validation error for Run\nstatus\n"
    "  Input should be 'pending', 'started', 'done', 'failed', 'escalated', 'stopped' or 'canceled'"
    " [type=literal_error, input_value=42, input_type=int]"
)


def _record_status(run_id: str, status: object) -> None:
    connection = sqlite3.connect(RUNS_DB)
    connection.row_factory = sqlite3.Row
    try:
        query = "SELECT * FROM events WHERE run_id = ? AND kind = 'run_upsert' ORDER BY run_seq DESC LIMIT 1"
        row = dict(connection.execute(query, (run_id,)).fetchone())
        top = connection.execute("SELECT MAX(run_seq) FROM events WHERE run_id = ?", (run_id,)).fetchone()[0]
        del row["seq"]
        row["run_seq"] = top + 1
        row["payload"] = json.dumps({**json.loads(row["payload"]), "status": status})
        columns = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        connection.execute(f"INSERT INTO events ({columns}) VALUES ({marks})", tuple(row.values()))
        connection.commit()
    finally:
        connection.close()


def _runstore(runs, bad_status):
    runstore = controller(runs=runs)
    if bad_status is not None:
        _record_status("r1", bad_status)
    return runstore


def _seen(result):
    if isinstance(result, RunRecorded):
        return RunRecorded({key: result.run[key] for key in SHOWN})
    if isinstance(result, RecordedUnreadable):
        return RecordedUnreadable("\n".join(line for line in result.reason.splitlines() if "errors.pydantic.dev" not in line))
    return result


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ((RecordedRunSeed("r1"),), None), WHEN,
        RunRecorded({"id": "r1", "status": "started", "repo_dir": str(REPO), "workflow": "task", "stories": []}),
        id="recorded",
    ),
    pytest.param(((), None), WHEN, RecordedUnreadable("JournalError: run 'r1' has no events"), id="unreadable"),
    pytest.param(((RecordedRunSeed("r1"),), 42), WHEN, RecordedUnreadable(STATUS_REFUSED), id="unreadable value"),
])
def test_read_recorded_run_result(given, when, then):
    assert _seen(_runstore(*given).read_recorded_run(when)) == then
