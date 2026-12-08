"""Use case: show one run's status."""
from datetime import timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_status_reader import FakeStatusReader, StoredRun
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusShown
from unlit.modules.runstore.domain.errors import (
    CorruptJournalError,
    RefusedValueError,
    StoreBusyError,
    StoreSchemaError,
)
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.status_read import EventCheck

REPO = Path("/work/repo")
OTHER = Path("/work/other")
STORE_ID = "0123456789abcdef0123456789abcdef"
AS_OF = 7

STORY = {
    "card_id": "story-1", "title": "The CLI", "level": 0, "status": "started", "tip_branch": None,
    "subtasks": [{
        "card_id": "card-1", "branch": "m1/task-card-1", "base_branch": "main", "status": "started", "worktree_path": None,
        "phases": [{
            "name": "implement", "kind": "agent", "status": "started", "started_at": NOW, "ended_at": None, "detail": None,
            "attempts": [{"n": 1, "status": "ok"}],
        }],
    }],
}
ROWS = [{"story": "story-1", "subtask": "card-1", "phase": "implement", "attempt": 1, "state": "ok"}]

REQUEST = ControlRow(run_id="run-a", seq=0, lease="t1", command="pause", requested_at=NOW - timedelta(minutes=1), handled_at=None)
REQUEST_VIEW = {"command": "pause", "requested_at": (NOW - timedelta(minutes=1)).isoformat(), "handled_at": None}

NO_EVENTS = {"checked": False, "reason": "no events", "mismatches": []}
CLEAN = {"checked": True, "reason": None, "mismatches": []}
LIVE = {"checked": False, "reason": "lease is live", "mismatches": []}
NO_CONTROL = {"lease": None, "requests": [], "claims": []}


def _tree(run_id: str, *, stories: tuple[dict, ...] = (STORY,), story_id: str | None = None,
          isolation_warning: str | None = None) -> dict[str, object]:
    return {
        "id": run_id, "workflow": "milestone", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m1/",
        "status": "started", "started_at": NOW, "milestone_id": "m-1",
        "config": {"max_concurrent_stories": 4, "story_id": story_id, "isolation_warning": isolation_warning},
        "stories": list(stories),
    }


def _lease(*, host: str = HERE, pid: int = 41, age: float = 5.0) -> LeaseRow:
    return LeaseRow(
        run_id="run-a", token="t1", pid=pid, host=host, acquired_at=NOW - timedelta(minutes=5),
        heartbeat_at=NOW - timedelta(seconds=age), accepting=True,
    )


def _lease_view(lease: LeaseRow, live: bool) -> dict[str, object]:
    return {
        "pid": lease.pid, "host": lease.host, "heartbeat_at": lease.heartbeat_at.isoformat(), "accepting": True,
        "live": live, "acquired_at": lease.acquired_at.isoformat(),
    }


def _data(tree: dict[str, object], *, rows: list[dict] = ROWS, control: dict = NO_CONTROL, integrity: dict = NO_EVENTS,
           warnings: list[str] | None = None) -> dict[str, object]:
    config = tree["config"]
    return {
        "run": {
            "id": tree["id"], "workflow": "milestone", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m1/",
            "status": "started", "started_at": NOW, "story_id": config["story_id"],
        },
        "stories": tree["stories"],
        "rows": rows,
        "control": control,
        "warnings": [] if warnings is None else warnings,
        "integrity": integrity,
        "as_of_seq": AS_OF,
        "store_id": STORE_ID,
    }


def _reader(*runs: StoredRun) -> FakeStatusReader:
    return FakeStatusReader(runs, as_of_seq=AS_OF, store_id=STORE_ID)


def _raising(error: BaseException) -> FakeStatusReader:
    return FakeStatusReader(raises=error)


IN_REPO = FakeRepoFolders({REPO: REPO}, {REPO})
NOWHERE = FakeRepoFolders({}, set())
CWD = FakeRepoFolders({Path("."): REPO}, {REPO})
MISSING = FakeRepoFolders({Path("missing"): Path("/work/missing")}, set())
A_FILE = FakeRepoFolders({}, set())

A = _tree("run-a")
LIVE_LEASE, STALE_LEASE, AT_30, FOREIGN_HOST = _lease(), _lease(age=31), _lease(age=30), _lease(host="other-host", pid=99)
SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
CORRUPT_ERROR = CorruptJournalError("journal line 3 is not JSON")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, events=EventCheck("compared"))), "folders": IN_REPO},
        ShowStatus("run-a", REPO), StatusShown(_data(A, integrity=CLEAN)), id="by-id-in-project",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A), StoredRun("run-b", OTHER, _tree("run-b")),
                           StoredRun("run-c", REPO, _tree("run-c"))), "folders": IN_REPO},
        ShowStatus(None, REPO), StatusShown(_data(_tree("run-c"))), id="latest-of-project",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-b", OTHER, _tree("run-b"))), "folders": NOWHERE},
        ShowStatus("run-b", None), StatusShown(_data(_tree("run-b"))), id="machine-wide-asks-no-folder",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-b", None, _tree("run-b"))), "folders": NOWHERE},
        ShowStatus("run-b", None), StatusShown(_data(_tree("run-b"))), id="machine-wide-without-a-projects-row",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A)), "folders": CWD},
        ShowStatus(None, None), StatusShown(_data(A)), id="no-id-no-folder-is-the-current-folder",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, _tree("run-a", stories=()))), "folders": IN_REPO},
        ShowStatus("run-a", REPO), StatusShown(_data(_tree("run-a", stories=()), rows=[])), id="died-before-first-phase",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, _tree("run-a", story_id="story-1"))), "folders": IN_REPO},
        ShowStatus("run-a", REPO), StatusShown(_data(_tree("run-a", story_id="story-1"))), id="story-run",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, _tree("run-a", isolation_warning="fell back to direct"))), "folders": IN_REPO},
        ShowStatus("run-a", REPO),
        StatusShown(_data(_tree("run-a", isolation_warning="fell back to direct"), warnings=["fell back to direct"])),
        id="isolation-warning",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, LIVE_LEASE, ("card:card-1",), (REQUEST,), EventCheck("compared"))),
         "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: True})},
        ShowStatus("run-a", REPO),
        StatusShown(_data(A, control={"lease": _lease_view(LIVE_LEASE, True), "requests": [REQUEST_VIEW], "claims": ["card:card-1"]},
               integrity=LIVE)),
        id="live-local-lease",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, STALE_LEASE, ("card:card-1",), (REQUEST,), EventCheck("compared"))),
         "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: True})},
        ShowStatus("run-a", REPO),
        StatusShown(
            _data(A, control={"lease": _lease_view(STALE_LEASE, False), "requests": [REQUEST_VIEW], "claims": []}, integrity=CLEAN)
        ),
        id="stale-lease-claims-hidden",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, LIVE_LEASE, ("card:card-1",), (), EventCheck("compared"))),
         "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: False})},
        ShowStatus("run-a", REPO),
        StatusShown(_data(A, control={"lease": _lease_view(LIVE_LEASE, False), "requests": [], "claims": []}, integrity=CLEAN)),
        id="dead-pid-local-lease-is-not-live",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, FOREIGN_HOST, ("card:card-1",))),
         "folders": IN_REPO, "processes": FakeProcesses(HERE, {})},
        ShowStatus("run-a", REPO),
        StatusShown(
            _data(A, control={"lease": _lease_view(FOREIGN_HOST, True), "requests": [], "claims": ["card:card-1"]}, integrity=LIVE)
        ),
        id="fresh-lease-of-another-host-is-live-without-a-probe",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, AT_30)), "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: True})},
        ShowStatus("run-a", REPO),
        StatusShown(_data(A, control={"lease": _lease_view(AT_30, True), "requests": [], "claims": []}, integrity=LIVE)),
        id="heartbeat-exactly-30s-is-live",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-b", OTHER, _tree("run-b"))), "folders": IN_REPO},
        ShowStatus("run-b", REPO),
        StatusRefused("UnknownRunError", "run 'run-b' is not in the projection for /work/repo (`unlit runs` lists the ones that are)"),
        id="unknown-in-project",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-b", OTHER, _tree("run-b"))), "folders": IN_REPO},
        ShowStatus(None, REPO),
        StatusRefused("UnknownRunError", "no run has been recorded for /work/repo, so there is no most recent run to report on;"
                                         " pass a run id or start one with `run --card`"),
        id="no-run-in-project",
    ),
    pytest.param(
        {"reader": _reader(), "folders": NOWHERE},
        ShowStatus("run-x", None),
        StatusRefused("UnknownRunError", "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"),
        id="unknown-machine-wide",
    ),
    pytest.param(
        {"reader": _raising(AssertionError("read before the folder was checked")), "folders": MISSING},
        ShowStatus(None, Path("missing")),
        StatusRefused("RepoDirError", "--repo-dir 'missing' is not a directory (resolved to /work/missing)"),
        id="repo-dir-missing",
    ),
    pytest.param(
        {"reader": _raising(AssertionError("read before the folder was checked")), "folders": A_FILE},
        ShowStatus(None, Path("/work/file")),
        StatusRefused("RepoDirError", "--repo-dir '/work/file' is not a directory (resolved to /work/file)"),
        id="repo-dir-is-a-file",
    ),
    pytest.param(
        {"reader": _raising(AssertionError("read before the folder was checked")), "folders": MISSING},
        ShowStatus("run-a", Path("missing")),
        StatusRefused("RepoDirError", "--repo-dir 'missing' is not a directory (resolved to /work/missing)"),
        id="repo-dir-refused-even-with-a-run-id",
    ),
    pytest.param({"reader": _raising(SCHEMA_ERROR)}, ShowStatus("run-a", None), StatusRefused("StoreSchemaError", str(SCHEMA_ERROR)),
                 id="store-schema"),
    pytest.param({"reader": _raising(BUSY_ERROR)}, ShowStatus("run-a", None), StatusRefused("StoreBusyError", str(BUSY_ERROR)),
                 id="store-busy"),
    pytest.param({"reader": _raising(CORRUPT_ERROR)}, ShowStatus("run-a", None),
                 StatusRefused("CorruptJournalError", "journal line 3 is not JSON"), id="corrupt-journal"),
    pytest.param({"reader": _raising(RefusedValueError("ValueError", "1 validation error for Run"))}, ShowStatus("run-a", None),
                 StatusRefused("ValueError", "1 validation error for Run"), id="validation"),
])
def test_status(given, when, then):
    assert controller(**given).status(when) == then


def test_an_error_the_controller_does_not_handle_propagates():
    with pytest.raises(RuntimeError, match="boom"):
        controller(_raising(RuntimeError("boom"))).status(ShowStatus("run-a", None))
