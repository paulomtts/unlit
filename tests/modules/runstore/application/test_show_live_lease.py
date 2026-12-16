"""Use case: show a run's lease while it is live."""
import os
from datetime import timedelta

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import NEWER_REFUSAL, controller, newer_store, wired
from unlit.modules.runstore.contract import (
    Applied,
    HandOffRun,
    HolderEntry,
    HoldRun,
    LeaseShown,
    ReadRefused,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
    ShowLiveLease,
)

LOCATED = REPO / ".." / "repo"
NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
WHEN = ShowLiveLease(LOCATED, "r9")
LIVE = LeaseShown(HolderEntry("r9", 77, "elsewhere", NOW))

SPENT_IDS = 1000


def elsewhere(run_id, claims=(), host="elsewhere", pid=77, now=NOW, alive=None):
    program = wired(host=host, now=now, alive=alive)
    for _ in range(SPENT_IDS):
        program.fakes.ids.new()
    runstore = program.runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id, claims))
    assert isinstance(hold, RunHeld), hold
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _runstore(held, newer):
    if held:
        elsewhere("r9")
    runstore = controller()
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param((True, False), WHEN, LeaseShown(HolderEntry("r9", 77, "elsewhere", NOW)), id="live"),
    pytest.param((False, False), WHEN, LeaseShown(None), id="none"),
    pytest.param((False, True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused busy"),
    pytest.param(
        (False, False), ShowLiveLease(NOWHERE, "r9"), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused",
    ),
])
def test_show_live_lease_result(given, when, then):
    assert _runstore(*given).show_live_lease(when) == then


def test_liveness_is_judged_at_the_clocks_now_on_this_host() -> None:
    elsewhere("r9")
    fresh = controller(now=NOW + timedelta(seconds=30)).show_live_lease(WHEN)
    stale = controller(now=NOW + timedelta(minutes=5)).show_live_lease(WHEN)
    alive = {4242: True, os.getpid(): True}
    elsewhere("r8", host=HERE, pid=4242, alive=alive)
    here = ShowLiveLease(LOCATED, "r8")
    running = controller(alive=alive).show_live_lease(here)
    gone = controller(alive={4242: False, os.getpid(): True}).show_live_lease(here)
    assert (fresh, stale, running, gone) == (
        LIVE,
        LeaseShown(None),
        LeaseShown(HolderEntry("r8", 4242, HERE, NOW)),
        LeaseShown(None),
    )
