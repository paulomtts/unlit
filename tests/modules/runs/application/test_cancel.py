"""Use case: ask the process that holds a run to stop it at its next phase boundary and close it for good."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.story_rig import a_bare_rig
from unlit.modules.runs.contract import CancelRun, ControlRefused, ControlRequested
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ControlRefusedError

RUN = "r1"

AT = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

EARLIER = AT - timedelta(seconds=3)

FOLDER = Path("rel/repo")

UNKNOWN = "run 'r1' is not in the projection (`unlit runs` lists the ones that are)"

NOT_RUNNING = (
    "run r1 is done, not started, so there is nothing to cancel; `unlit status r1` shows it, and `unlit resume r1`"
    " continues a stopped or escalated run"
)

DEAD = (
    "run r1 is not running: its lease is held by pid 41 on h, last heartbeat 31s ago; `unlit resume r1` picks it up, or"
    " `unlit reset r1` closes it"
)

CLOSING = "run r1 is finishing and no longer accepts pause or cancel; `unlit status r1` shows how it ends"

REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {RUN: ControlRequest("cancel", "cancel", AT, False)}, CancelRun(RUN, FOLDER),
        ControlRequested({
            "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": AT.isoformat(),
            "already_requested": False,
            "message": "cancel requested for run r1; it stops at its next phase boundary and cannot be resumed",
        }),
        id="requested",
    ),
    pytest.param(
        {RUN: ControlRequest("cancel", "cancel", EARLIER, True)}, CancelRun(RUN, FOLDER),
        ControlRequested({
            "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": EARLIER.isoformat(),
            "already_requested": True, "message": "cancel was already requested for run r1; the effective request is cancel",
        }),
        id="already-requested",
    ),
    pytest.param({}, CancelRun(RUN, FOLDER), ControlRefused("UnknownRunError", UNKNOWN), id="unknown-run"),
    pytest.param(
        {RUN: ControlRefusedError("NotRunningError", NOT_RUNNING)}, CancelRun(RUN, FOLDER),
        ControlRefused("NotRunningError", NOT_RUNNING), id="not-running",
    ),
    pytest.param(
        {RUN: ControlRefusedError("DeadRunError", DEAD)}, CancelRun(RUN, FOLDER), ControlRefused("DeadRunError", DEAD),
        id="dead-run",
    ),
    pytest.param(
        {RUN: ControlRefusedError("NotAcceptingError", CLOSING)}, CancelRun(RUN, FOLDER),
        ControlRefused("NotAcceptingError", CLOSING), id="not-accepting",
    ),
    pytest.param(
        {RUN: ControlRefusedError("RepoDirError", REPO_DIR)}, CancelRun(RUN, FOLDER), ControlRefused("RepoDirError", REPO_DIR),
        id="repo-dir",
    ),
])
def test_cancel(given, when, then):
    rig = a_bare_rig()
    rig.records.control_answers.update(given)
    assert controller(rig).cancel(when) == then


def test_a_cancel_asks_the_records_once_with_the_run_and_the_folder_as_given():
    rig = a_bare_rig()
    rig.records.control_answers[RUN] = ControlRequest("cancel", "cancel", AT, False)

    controller(rig).cancel(CancelRun(RUN, FOLDER))

    assert rig.journal == [("request_control", RUN, "cancel", FOLDER)]
