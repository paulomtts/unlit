"""Use case: record a pause or a cancel for the process that holds a run."""

from datetime import timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_control_requests import FakeControlRequests
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.contract import ControlRecord, ControlRecorded, ControlRequestRefused, RequestControl
from unlit.modules.runstore.domain.errors import (
    DeadRunError,
    NotAcceptingError,
    NotRunningError,
    StoreSchemaError,
    UnknownRunError,
)
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow

REPO = Path("/work/repo")

RUN = "run-c"

IN_REPO = FakeRepoFolders({REPO: REPO}, {REPO})

NOWHERE = FakeRepoFolders({Path("missing"): Path("/work/missing")}, set())

NEW_PAUSE = ControlRecord(row=ControlRow(RUN, 0, "life-2", "pause", NOW, None), already=False, effective="pause")

COVERED = ControlRecord(
    row=ControlRow(RUN, 0, "life-2", "cancel", NOW - timedelta(seconds=3), None), already=True, effective="cancel"
)


def _lease(*, host: str = HERE, pid: int = 41, age: float = 5.0) -> LeaseRow:
    return LeaseRow(
        run_id=RUN, token="life-2", pid=pid, host=host, acquired_at=NOW - timedelta(minutes=5),
        heartbeat_at=NOW - timedelta(seconds=age), accepting=True,
    )


UNKNOWN = UnknownRunError(RUN, None, control=True)

NOT_RUNNING = NotRunningError(RUN, "stopped", "pause")

DEAD = DeadRunError(RUN, _lease(age=31), NOW)

CLOSING = NotAcceptingError(RUN)

SCHEMA = StoreSchemaError(Path("/d/runs.db"), 2, 1)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"control_requests": FakeControlRequests(NEW_PAUSE), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRecorded(NEW_PAUSE), id="recorded",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(COVERED), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRecorded(COVERED), id="already-recorded",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=UNKNOWN), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("UnknownRunError", str(UNKNOWN)), id="unknown-run",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=NOT_RUNNING), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("NotRunningError", str(NOT_RUNNING)), id="not-running",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=DEAD), "folders": IN_REPO}, RequestControl(RUN, "cancel", REPO),
        ControlRequestRefused("DeadRunError", str(DEAD)), id="dead-run",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=CLOSING), "folders": IN_REPO}, RequestControl(RUN, "cancel", REPO),
        ControlRequestRefused("NotAcceptingError", str(CLOSING)), id="not-accepting",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(raises=SCHEMA), "folders": IN_REPO}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("StoreSchemaError", str(SCHEMA)), id="store-schema",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(NEW_PAUSE), "folders": NOWHERE}, RequestControl(RUN, "pause", Path("missing")),
        ControlRequestRefused("RepoDirError", "--repo-dir 'missing' is not a directory (resolved to /work/missing)"),
        id="repo-dir-missing",
    ),
    pytest.param(
        {"control_requests": FakeControlRequests(NEW_PAUSE), "folders": IN_REPO}, RequestControl(RUN, "resume", REPO),
        ControlRequestRefused("ValueError", "unknown control command 'resume'; expected one of pause, cancel"),
        id="unknown-command",
    ),
])
def test_request_control(given, when, then):
    assert controller(**given).request_control(when) == then


def test_one_now_judges_liveness_and_stamps_the_request():
    port, clock = FakeControlRequests(NEW_PAUSE), FakeClock(NOW)
    runstore = controller(control_requests=port, folders=IN_REPO, clock=clock)

    runstore.request_control(RequestControl(RUN, "pause", REPO))
    clock.advance(5)
    runstore.request_control(RequestControl(RUN, "cancel", REPO))

    assert (port.calls, clock.reads) == (
        [(RUN, "pause", REPO, NOW), (RUN, "cancel", REPO, NOW + timedelta(seconds=5))], 2
    )


@pytest.mark.parametrize("folders, when", [
    pytest.param(
        FakeRepoFolders({}, set(), raises=AssertionError("located before the command was checked")),
        RequestControl(RUN, "resume", REPO), id="unknown-command",
    ),
    pytest.param(NOWHERE, RequestControl(RUN, "pause", Path("missing")), id="repo-dir-missing"),
])
def test_nothing_is_asked_before_the_command_and_the_folder_are_checked(folders, when):
    port, clock = FakeControlRequests(NEW_PAUSE), FakeClock(NOW)

    answer = controller(control_requests=port, folders=folders, clock=clock).request_control(when)

    assert (type(answer), port.calls, clock.reads) == (ControlRequestRefused, [], 0)


@pytest.mark.parametrize("lease, alive, verdict", [
    pytest.param(_lease(), {41: True}, True, id="fresh-here-alive"),
    pytest.param(_lease(), {41: False}, False, id="fresh-here-dead-pid"),
    pytest.param(_lease(host="other-host", pid=99), {}, True, id="fresh-other-host-dead-pid"),
    pytest.param(_lease(age=30), {41: True}, True, id="heartbeat-on-the-boundary"),
    pytest.param(_lease(age=31), {41: True}, False, id="stale-31s"),
])
def test_liveness_is_judged_on_this_host(lease, alive, verdict):
    port = FakeControlRequests(NEW_PAUSE, probe=[lease])

    controller(control_requests=port, folders=IN_REPO, processes=FakeProcesses(HERE, alive)).request_control(
        RequestControl(RUN, "pause", REPO)
    )

    assert port.verdicts == [(verdict,)]


def test_the_store_is_asked_as_the_located_repository_not_as_the_path_typed():
    port = FakeControlRequests(NEW_PAUSE)
    folders = FakeRepoFolders({Path("rel/repo"): REPO}, {REPO})

    controller(control_requests=port, folders=folders).request_control(RequestControl(RUN, "pause", Path("rel/repo")))

    assert port.calls == [(RUN, "pause", REPO, NOW)]
