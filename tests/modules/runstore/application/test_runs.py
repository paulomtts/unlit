"""Use case: list a project's runs, or every project's."""
import sqlite3
from collections.abc import Callable
from datetime import datetime, timedelta

import pytest
from pydantic import ValidationError

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    controller,
    newer_store,
    rewrite_run,
    wired,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    Applied,
    ApplyControls,
    HandOffRun,
    HoldRun,
    ListRuns,
    Recorded,
    RecordRun,
    ReleaseRun,
    RunHeld,
    RunsRefused,
    RunsShown,
    SetLeaseHolder,
    ShowEvents,
    ShowStatus,
)
from unlit.modules.runstore.domain.run_summary import RunSummary

OTHER = SANDBOX / "other"
MISSING = SANDBOX / "missing"
A_FILE = SANDBOX / "file"
SEEDS = (RecordedRunSeed("run-a"), RecordedRunSeed("run-b", repository=OTHER), RecordedRunSeed("run-c"))
LISTING = ListRuns(REPO, False, None, None)
EVERY_PROJECT = ListRuns(REPO, True, None, None)
HEAD = ShowEvents(None, True, None, None, None, None, None)
SECOND = timedelta(seconds=1)


def running(
    run_id: str,
    *,
    host: str = "elsewhere",
    pid: int = 41,
    now: datetime = NOW,
    accepting: bool = True,
) -> None:
    """Leave the run `run_id` of `REPO` recorded and leased, at `now`, to `pid` on `host` by another program, its
    control window closed unless `accepting`."""
    runstore = wired(host=host, now=now).runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id))
    assert isinstance(hold, RunHeld), hold
    recorded = runstore.record_run(RecordRun(RecordedRunSeed(run_id).run_row()))
    assert isinstance(recorded, Recorded), recorded
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    if not accepting:
        runstore.apply_controls(ApplyControls(hold.token, lambda: None, StopSignal()))
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _seeds() -> None:
    wired(runs=SEEDS)


def _other_only() -> None:
    wired(runs=(RecordedRunSeed("run-b", repository=OTHER),))


def _nothing() -> None:
    return None


def _a_file() -> None:
    A_FILE.write_text("not a folder")


def _run_c_here() -> None:
    running("run-c", host=HERE)


def _run_c_closed() -> None:
    running("run-c", host=HERE, accepting=False)


def _run_c_other_host() -> None:
    running("run-c", host="other-host", pid=99)


def _two_leases() -> None:
    running("run-a", host=HERE, now=NOW - SECOND)
    running("run-c", host=HERE)


def _bogus_status() -> None:
    wired(runs=(RecordedRunSeed("run-a"),))
    rewrite_run("run-a", status="bogus")


def _lease(*, live: bool, host: str = HERE, pid: int = 41, heartbeat_at: datetime = NOW, accepting: bool = True):
    return {"live": live, "pid": pid, "host": host, "heartbeat_at": heartbeat_at.isoformat(), "accepting": accepting}


def _entry(run_id: str, repo=REPO, lease: dict[str, object] | None = None, project_id: int = 1) -> dict[str, object]:
    return {"id": run_id, "repo_dir": repo, "project": {"id": project_id, "repo_dir": repo}, "lease": lease}


FIRST_IN_FULL = {
    "id": "run-c", "workflow": "task", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "t",
    "status": "started", "started_at": None, "milestone_id": None, "card_id": None, "story_id": None, "lease": None,
    "progress": {"stories": {"done": 0, "total": 0}, "subtasks": {"done": 0, "total": 0}, "current": None},
    "project": {"id": 1, "repo_dir": REPO},
}


def _bogus_refusal() -> str:
    """Pydantic's message for `run-a`'s summary row with the status `bogus`."""
    try:
        RunSummary.model_validate({**FIRST_IN_FULL, "id": "run-a", "status": "bogus"})
    except ValidationError as error:
        return str(error)
    raise AssertionError("RunSummary accepted the status bogus")


BOGUS_REFUSAL = _bogus_refusal()


def _data(*entries: dict[str, object]) -> dict[str, object]:
    return {"runs": list(entries), "as_of_seq": None, "store_id": None}


def _cut(shown: object, then: object) -> object:
    """`shown` with each entry cut to the keys of the entry `then` expects at its place; any other answer as it is."""
    if not isinstance(shown, RunsShown) or not isinstance(then, RunsShown):
        return shown
    expected = then.data["runs"]
    entries = [
        {key: entry[key] for key in (expected[at] if at < len(expected) else entry)}
        for at, entry in enumerate(shown.data["runs"])
    ]
    return RunsShown({**shown.data, "runs": entries})


def _filled(program: RunstoreController, then: object) -> object:
    """`then` with `as_of_seq` the store's head and `store_id` the one a second read by `program` answers; any other
    answer as it is."""
    if not isinstance(then, RunsShown):
        return then
    head = program.events(HEAD).data["head"]
    store_id = program.runs(EVERY_PROJECT).data["store_id"]
    return RunsShown({**then.data, "as_of_seq": head, "store_id": store_id})


@pytest.mark.parametrize("given, program, when, then", [
    pytest.param(_seeds, {}, LISTING, RunsShown(_data(FIRST_IN_FULL, _entry("run-a"))), id="project-listing"),
    pytest.param(_other_only, {}, LISTING, RunsShown(_data()), id="empty-project"),
    pytest.param(
        _seeds, {}, ListRuns(MISSING, True, None, None),
        RunsShown(_data(_entry("run-c"), _entry("run-b", OTHER, project_id=2), _entry("run-a"))), id="all-projects-asks-no-folder",
    ),
    pytest.param(
        _run_c_here, {"now": NOW + 5 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=True)))), id="live-lease-fresh-here",
    ),
    pytest.param(
        _run_c_here, {"now": NOW + 30 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=True)))), id="live-lease-boundary-30s",
    ),
    pytest.param(
        _run_c_other_host, {"now": NOW + 5 * SECOND, "alive": {}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=True, host="other-host", pid=99)))),
        id="live-lease-other-host-unprobed",
    ),
    pytest.param(
        _run_c_closed, {"now": NOW + 5 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=True, accepting=False)))), id="live-lease-not-accepting",
    ),
    pytest.param(
        _run_c_here, {"now": NOW + 31 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=False)))), id="dead-lease-stale",
    ),
    pytest.param(
        _run_c_here, {"now": NOW + 5 * SECOND, "alive": {41: False}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=False)))), id="dead-lease-dead-pid-here",
    ),
    pytest.param(
        _two_leases, {"now": NOW + 30 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(
            _entry("run-c", lease=_lease(live=True)), _entry("run-a", lease=_lease(live=False, heartbeat_at=NOW - SECOND)),
        )),
        id="one-now-for-the-listing",
    ),
    pytest.param(
        newer_store, {}, ListRuns(REPO, False, 0, None), RunsRefused("CliError", "--limit must be at least 1, got 0"),
        id="limit-zero",
    ),
    pytest.param(
        newer_store, {}, ListRuns(REPO, False, -1, None), RunsRefused("CliError", "--limit must be at least 1, got -1"),
        id="limit-negative",
    ),
    pytest.param(
        newer_store, {}, ListRuns(REPO, False, None, "run-a"), RunsRefused("CliError", "--before requires --limit"),
        id="before-without-limit",
    ),
    pytest.param(
        _nothing, {}, ListRuns(MISSING, False, None, None),
        RunsRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING.resolve()})"),
        id="repo-dir-missing",
    ),
    pytest.param(
        _a_file, {}, ListRuns(A_FILE, False, None, None),
        RunsRefused("RepoDirError", f"--repo-dir '{A_FILE}' is not a directory (resolved to {A_FILE.resolve()})"),
        id="repo-dir-is-a-file",
    ),
    pytest.param(
        _seeds, {}, ListRuns(REPO, False, 1, "yesterday"),
        RunsRefused(
            "UnknownRunError",
            "--before 'yesterday' is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)",
        ),
        id="unknown-cursor",
    ),
    pytest.param(newer_store, {}, EVERY_PROJECT, RunsRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema"),
    pytest.param(_bogus_status, {}, EVERY_PROJECT, RunsRefused("ValidationError", BOGUS_REFUSAL), id="validation"),
])
def test_runs(given: Callable[[], None], program, when, then):
    """`given` writes the store; `program` wires the reading program."""
    given()
    runstore = controller(**program)
    shown = runstore.runs(when)
    assert _cut(shown, then) == _filled(runstore, then)


def test_one_now_judges_the_whole_listing():
    _two_leases()
    w = wired(now=NOW + 30 * SECOND, alive={41: True})
    reads = w.fakes.clock.reads

    shown = w.runstore.runs(LISTING)

    assert (w.fakes.clock.reads - reads, [entry["lease"]["live"] for entry in shown.data["runs"]]) == (1, [True, False])


def test_the_first_run_listed_is_the_one_status_defaults_to():
    runstore = controller(runs=(RecordedRunSeed("run-a"), RecordedRunSeed("run-c")))

    listed, shown = runstore.runs(LISTING), runstore.status(ShowStatus(None, REPO))

    assert (listed.data["runs"][0]["id"], shown.data["run"]["id"]) == ("run-c", "run-c")


def test_an_error_the_controller_does_not_handle_propagates():
    UNLIT.mkdir(parents=True)
    RUNS_DB.write_bytes(b"this is not a database")
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        controller().runs(EVERY_PROJECT)
