"""Use case: close a run nobody is driving by recording it canceled under its own lease."""

from datetime import timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.story_rig import NOW, a_bare_rig
from tests.modules.runs.builders import a_checkpoint, a_milestone_run
from unlit.modules.runs.contract import ResetRefused, ResetRun, RunReset
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.errors import RecordsRefusedError

RUN = "r1"

FOLDER = Path("rel/repo")

STOPPED = a_milestone_run(RUN, status="stopped", workflow="task")

DONE = a_milestone_run(RUN, status="done", workflow="task")

CANCELED_RUN = a_milestone_run(RUN, status="canceled", workflow="task")

CARD = a_checkpoint("card-1", 1, "turn", run_id=RUN)

OTHER_OPEN = a_checkpoint("card-1", 2, "turn", run_id="r0")

LIVE = LeaseHolder(run_id=RUN, pid=41, host="h", heartbeat_at=NOW - timedelta(seconds=5))

DEAD = LeaseHolder(run_id=RUN, pid=7, host="old", heartbeat_at=NOW - timedelta(minutes=10))

BUSY = "the store stayed busy"

REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"

UNKNOWN = "run 'r1' is not in the projection for /repo (`unlit runs` lists the ones that are)"

LIVE_TEXT = (
    "run r1 is still running in pid 41 on h (heartbeat 5s ago); `unlit cancel r1` stops it, and `unlit reset` is for a"
    " run nobody is driving"
)

STATUS_TEXT = "run r1 is still running in pid 41 on h (heartbeat 5s ago); wait for it to exit, or `unlit status r1`"

DONE_TEXT = "run r1 finished (done), so there is nothing to close; start new work with `unlit run`"

CANCELED_MESSAGE = (
    "run r1 is canceled; `unlit resume r1` refuses it, and a relaunch starts its cards from their first phase"
)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"runs": {RUN: STOPPED}, "checkpoints": [CARD], "open_checkpoints": {("card-1", "task"): OTHER_OPEN}},
        ResetRun(RUN, FOLDER),
        RunReset({
            "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False,
            "cards": [{"card_id": "card-1", "workflow": "task", "open_in": "r0"}], "message": CANCELED_MESSAGE,
        }),
        id="reset",
    ),
    pytest.param(
        {"runs": {RUN: STOPPED}}, ResetRun(RUN, FOLDER),
        RunReset({
            "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False, "cards": [],
            "message": CANCELED_MESSAGE,
        }),
        id="no-checkpoint",
    ),
    pytest.param(
        {"runs": {RUN: CANCELED_RUN}}, ResetRun(RUN, FOLDER),
        RunReset({
            "run_id": RUN, "previous_status": "canceled", "status": "canceled", "already_canceled": True, "cards": [],
            "message": "run r1 was already canceled; nothing was written",
        }),
        id="already-canceled",
    ),
    pytest.param(
        {"runs": {RUN: STOPPED}, "took_over": DEAD}, ResetRun(RUN, FOLDER),
        RunReset({
            "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False, "cards": [],
            "message": CANCELED_MESSAGE,
            "took_over": {"pid": 7, "host": "old", "heartbeat_at": DEAD.heartbeat_at.isoformat()},
        }),
        id="took-over",
    ),
    pytest.param({}, ResetRun(RUN, FOLDER), ResetRefused("UnknownRunError", UNKNOWN), id="unknown-run"),
    pytest.param(
        {"runs": {RUN: STOPPED}, "leases": [LIVE]}, ResetRun(RUN, FOLDER), ResetRefused("RunIsLiveError", LIVE_TEXT),
        id="live",
    ),
    pytest.param(
        {"runs": {RUN: STOPPED}, "refusal": LIVE}, ResetRun(RUN, FOLDER), ResetRefused("RunIsLiveError", STATUS_TEXT),
        id="live-at-hold",
    ),
    pytest.param({"runs": {RUN: DONE}}, ResetRun(RUN, FOLDER), ResetRefused("NotResettableError", DONE_TEXT), id="done"),
    pytest.param(
        {"runs": {RUN: STOPPED}, "held_runs": {RUN: DONE}}, ResetRun(RUN, FOLDER),
        ResetRefused("NotResettableError", DONE_TEXT), id="done-under-hold",
    ),
    pytest.param(
        {"runs": {RUN: STOPPED}, "located": RecordsRefusedError("RepoDirError", REPO_DIR)}, ResetRun(RUN, FOLDER),
        ResetRefused("RepoDirError", REPO_DIR), id="repo-dir",
    ),
    pytest.param(
        {"runs": {RUN: STOPPED}, "hold_refusal": RecordsRefusedError("StoreBusyError", BUSY)}, ResetRun(RUN, FOLDER),
        ResetRefused("StoreBusyError", BUSY), id="store-busy-at-hold",
    ),
    pytest.param(
        {"runs": {RUN: STOPPED}, "checkpoints": [CARD],
         "open_checkpoints": {("card-1", "task"): RecordsRefusedError("StoreBusyError", BUSY)}},
        ResetRun(RUN, FOLDER), ResetRefused("StoreBusyError", BUSY), id="store-busy",
    ),
])
def test_reset(given, when, then):
    rig = a_bare_rig()
    rig.records = FakeRunRecords(rig.journal, **given)
    assert controller(rig).reset(when) == then


def test_a_reset_locates_the_folder_as_given():
    rig = a_bare_rig()
    rig.records = FakeRunRecords(rig.journal, runs={RUN: STOPPED})

    controller(rig).reset(ResetRun(RUN, FOLDER))

    assert rig.records.located_from == [FOLDER]
