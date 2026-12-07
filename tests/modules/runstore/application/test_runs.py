"""Use case: list a project's runs, or every project's."""
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_runs_reader import FakeRunsReader, ListedRun
from tests.fakes.fake_status_reader import FakeStatusReader, StoredRun
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.contract import ListRuns, RunsRefused, RunsShown, ShowStatus
from unlit.modules.runstore.domain.errors import RefusedValueError, StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_summary import ProgressCount, RunProgress, RunProject, RunSummary

REPO = Path("/work/repo")
OTHER = Path("/work/other")
STORE_ID = "0123456789abcdef0123456789abcdef"
AS_OF = 7


def _summary(run_id: str, started_at: datetime, repo: Path, project_id: int) -> RunSummary:
    return RunSummary(
        id=run_id, workflow="milestone", repo_dir=repo, base_branch="main", branch_prefix="m1/", status="started",
        started_at=started_at, milestone_id="m-1",
        progress=RunProgress(stories=ProgressCount(done=0, total=1), subtasks=ProgressCount(done=0, total=1), current=None),
        project=RunProject(id=project_id, repo_dir=repo),
    )


A = _summary("run-a", NOW - timedelta(days=1), REPO, 1)
B = _summary("run-b", NOW - timedelta(hours=1), OTHER, 2)
C = _summary("run-c", NOW, REPO, 1)


def _lease(*, host: str = HERE, pid: int = 41, age: float = 5.0, accepting: bool = True) -> LeaseRow:
    return LeaseRow(
        run_id="run-c", token="t1", pid=pid, host=host, acquired_at=NOW - timedelta(minutes=5),
        heartbeat_at=NOW - timedelta(seconds=age), accepting=accepting,
    )


FRESH, AT_30, STALE = _lease(), _lease(age=30), _lease(age=31)
FOREIGN_HOST, NOT_ACCEPTING = _lease(host="other-host", pid=99), _lease(accepting=False)


def _lease_view(lease: LeaseRow, live: bool) -> dict[str, object]:
    return {
        "live": live, "pid": lease.pid, "host": lease.host, "heartbeat_at": lease.heartbeat_at.isoformat(),
        "accepting": lease.accepting,
    }


def _entry(summary: RunSummary, lease: dict[str, object] | None = None) -> dict[str, object]:
    return {**summary.model_dump(), "lease": lease}


def _data(*entries: dict[str, object]) -> dict[str, object]:
    return {"runs": list(entries), "as_of_seq": AS_OF, "store_id": STORE_ID}


def _reader(*runs: ListedRun) -> FakeRunsReader:
    return FakeRunsReader(runs, as_of_seq=AS_OF, store_id=STORE_ID)


def _all() -> FakeRunsReader:
    return _reader(ListedRun(C, REPO), ListedRun(B, OTHER), ListedRun(A, REPO))


def _raising(error: BaseException) -> FakeRunsReader:
    return FakeRunsReader(raises=error)


def _refusing() -> FakeRunsReader:
    return _raising(AssertionError("read before the arguments and the folder were checked"))


IN_REPO = FakeRepoFolders({REPO: REPO}, {REPO})
NOWHERE = FakeRepoFolders({}, set())
MISSING = FakeRepoFolders({Path("missing"): Path("/work/missing")}, set())
A_FILE = FakeRepoFolders({}, set())

SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
ALIVE_41 = FakeProcesses(HERE, {41: True})


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"runs_reader": _all(), "folders": IN_REPO}, ListRuns(REPO, False, None, None),
        RunsShown(_data(_entry(C), _entry(A))), id="project-listing",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(B, OTHER)), "folders": IN_REPO}, ListRuns(REPO, False, None, None),
        RunsShown(_data()), id="empty-project",
    ),
    pytest.param(
        {"runs_reader": _all(), "folders": NOWHERE}, ListRuns(Path("missing"), True, None, None),
        RunsShown(_data(_entry(C), _entry(B), _entry(A))), id="all-projects-asks-no-folder",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, FRESH)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(FRESH, True)))), id="live-lease-fresh-here",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, AT_30)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(AT_30, True)))), id="live-lease-boundary-30s",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, FOREIGN_HOST)), "folders": IN_REPO, "processes": FakeProcesses(HERE, {})},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(FOREIGN_HOST, True)))),
        id="live-lease-other-host-unprobed",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, NOT_ACCEPTING)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(NOT_ACCEPTING, True)))),
        id="live-lease-not-accepting",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, STALE)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(STALE, False)))), id="dead-lease-stale",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, FRESH)), "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: False})},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(FRESH, False)))),
        id="dead-lease-dead-pid-here",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, AT_30), ListedRun(A, REPO, STALE)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None),
        RunsShown(_data(_entry(C, _lease_view(AT_30, True)), _entry(A, _lease_view(STALE, False)))),
        id="one-now-for-the-listing",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": NOWHERE}, ListRuns(REPO, False, 0, None),
        RunsRefused("CliError", "--limit must be at least 1, got 0"), id="limit-zero",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": NOWHERE}, ListRuns(REPO, False, -1, None),
        RunsRefused("CliError", "--limit must be at least 1, got -1"), id="limit-negative",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": NOWHERE}, ListRuns(REPO, False, None, "run-a"),
        RunsRefused("CliError", "--before requires --limit"), id="before-without-limit",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": MISSING}, ListRuns(Path("missing"), False, None, None),
        RunsRefused("RepoDirError", "--repo-dir 'missing' is not a directory (resolved to /work/missing)"),
        id="repo-dir-missing",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": A_FILE}, ListRuns(Path("/work/file"), False, None, None),
        RunsRefused("RepoDirError", "--repo-dir '/work/file' is not a directory (resolved to /work/file)"),
        id="repo-dir-is-a-file",
    ),
    pytest.param(
        {"runs_reader": _all(), "folders": IN_REPO}, ListRuns(REPO, False, 1, "yesterday"),
        RunsRefused(
            "UnknownRunError",
            "--before 'yesterday' is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)",
        ),
        id="unknown-cursor",
    ),
    pytest.param(
        {"runs_reader": _raising(SCHEMA_ERROR)}, ListRuns(REPO, True, None, None),
        RunsRefused("StoreSchemaError", str(SCHEMA_ERROR)), id="store-schema",
    ),
    pytest.param(
        {"runs_reader": _raising(BUSY_ERROR)}, ListRuns(REPO, True, None, None),
        RunsRefused("StoreBusyError", str(BUSY_ERROR)), id="store-busy",
    ),
    pytest.param(
        {"runs_reader": _raising(RefusedValueError("ValueError", "1 validation error for RunSummary"))}, ListRuns(REPO, True, None, None),
        RunsRefused("ValueError", "1 validation error for RunSummary"), id="validation",
    ),
])
def test_runs(given, when, then):
    assert controller(**given).runs(when) == then


def test_one_now_judges_the_whole_listing():
    clock = FakeClock(NOW)
    reader = _reader(ListedRun(C, REPO, AT_30), ListedRun(A, REPO, STALE))
    shown = controller(runs_reader=reader, folders=IN_REPO, processes=ALIVE_41, clock=clock).runs(ListRuns(REPO, False, None, None))
    assert (clock.reads, reader.calls, [entry["lease"]["live"] for entry in shown.data["runs"]]) == (
        1, [(REPO, None, None)], [True, False]
    )


def _tree(run_id: str) -> dict[str, object]:
    return {
        "id": run_id, "workflow": "milestone", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m1/",
        "status": "started", "started_at": NOW, "milestone_id": "m-1",
        "config": {"story_id": None, "isolation_warning": None}, "stories": [],
    }


def test_the_first_run_listed_is_the_one_status_defaults_to():
    status_reader = FakeStatusReader(
        (StoredRun("run-a", REPO, _tree("run-a")), StoredRun("run-c", REPO, _tree("run-c"))), as_of_seq=AS_OF, store_id=STORE_ID
    )
    both = controller(reader=status_reader, runs_reader=_reader(ListedRun(C, REPO), ListedRun(A, REPO)), folders=IN_REPO)
    listed, shown = both.runs(ListRuns(REPO, False, None, None)), both.status(ShowStatus(None, REPO))
    assert (listed.data["runs"][0]["id"], shown.data["run"]["id"]) == ("run-c", "run-c")


def test_an_error_the_controller_does_not_handle_propagates():
    with pytest.raises(RuntimeError, match="boom"):
        controller(runs_reader=_raising(RuntimeError("boom"))).runs(ListRuns(REPO, True, None, None))


def test_a_value_error_that_is_no_refusal_propagates():
    with pytest.raises(ValueError, match="a bug"):
        controller(runs_reader=_raising(ValueError("a bug"))).runs(ListRuns(REPO, True, None, None))
