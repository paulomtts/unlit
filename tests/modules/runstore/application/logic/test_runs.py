import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.runs import runs_payload
from unlit.modules.runstore.application.logic.status import lease_fields
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
from unlit.modules.runstore.domain.runs_read import RunsEntry, RunsRead

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
REPO = Path("/work/repo")

PROGRESS = RunProgress(
    stories=ProgressCount(done=1, total=2),
    subtasks=ProgressCount(done=0, total=3),
    current=ProgressCurrent(card="card-1", phase="implement", attempt=2),
)

LEASE = LeaseRow(
    run_id="run-a", token="t1", pid=41, host="h", acquired_at=NOW - timedelta(minutes=5),
    heartbeat_at=NOW - timedelta(seconds=5), accepting=True,
)

ENTRY_KEYS = [
    "id", "workflow", "repo_dir", "base_branch", "branch_prefix", "status", "started_at", "milestone_id", "card_id",
    "story_id", "lease", "progress", "project",
]


def _summary(**fields: object) -> RunSummary:
    return RunSummary(**{
        "id": "run-a", "workflow": "milestone", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m1/",
        "status": "started", "started_at": NOW, "milestone_id": "m-1", "progress": PROGRESS,
        "project": RunProject(id=1, repo_dir=REPO), **fields,
    })


def _read(*entries: RunsEntry, as_of_seq: int = 3, store_id: str | None = "s") -> RunsRead:
    return RunsRead(as_of_seq=as_of_seq, store_id=store_id, entries=entries)


@pytest.mark.parametrize("lease, live, shown", [
    pytest.param(None, False, None, id="no-lease"),
    pytest.param(LEASE, True, lease_fields(LEASE, True), id="live-lease"),
    pytest.param(LEASE, False, lease_fields(LEASE, False), id="dead-lease-fields-still-filled"),
])
def test_an_entry_is_the_summary_with_its_lease(lease, live, shown):
    summary = _summary()
    assert runs_payload(_read(RunsEntry(summary, lease, live)))["runs"] == [{**summary.model_dump(), "lease": shown}]


@pytest.mark.parametrize("summary, carried", [
    pytest.param(
        _summary(workflow="task", milestone_id=None, card_id="card-1"),
        {"milestone_id": None, "card_id": "card-1", "story_id": None},
        id="card-run",
    ),
    pytest.param(_summary(), {"milestone_id": "m-1", "card_id": None, "story_id": None}, id="milestone-run"),
    pytest.param(
        _summary(story_id="story-1"), {"milestone_id": "m-1", "card_id": None, "story_id": "story-1"}, id="story-run"
    ),
])
def test_entries_have_exactly_their_keys(summary, carried):
    entry = runs_payload(_read(RunsEntry(summary, LEASE, True)))["runs"][0]
    progress = entry["progress"]
    counts = [progress[level][count] for level in ("stories", "subtasks") for count in ("done", "total")]
    assert (list(entry), sorted(entry["lease"]), {key: entry[key] for key in carried}) == (
        ENTRY_KEYS, ["accepting", "heartbeat_at", "host", "live", "pid"], carried
    )
    assert (list(progress), list(progress["current"]), [type(count) for count in counts]) == (
        ["stories", "subtasks", "current"], ["card", "phase", "attempt"], [int, int, int, int]
    )


def test_the_payload_keeps_entry_order_and_the_snapshot_values():
    payload = runs_payload(_read(
        RunsEntry(_summary(id="run-b"), None, False), RunsEntry(_summary(id="run-a"), None, False), as_of_seq=9,
        store_id=None,
    ))
    printed = json.loads(json.dumps(payload, default=str))["runs"][0]
    assert (list(payload), [entry["id"] for entry in payload["runs"]], payload["as_of_seq"], payload["store_id"]) == (
        ["runs", "as_of_seq", "store_id"], ["run-b", "run-a"], 9, None
    )
    assert (printed["repo_dir"], printed["started_at"], printed["project"]["repo_dir"]) == (
        "/work/repo", "2026-10-07 12:00:00+00:00", "/work/repo"
    )
