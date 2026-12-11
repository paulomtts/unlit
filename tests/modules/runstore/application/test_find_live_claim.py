"""Use case: find the first key another run's live lease holds."""
from datetime import timedelta

import pytest

from tests.fakes.edges import NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import controller, wired
from unlit.modules.runstore.contract import (
    Applied,
    ClaimEntry,
    ClaimFound,
    FindLiveClaim,
    HandOffRun,
    HolderEntry,
    HoldRun,
    ReadRefused,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
)

LOCATED = REPO / ".." / "repo"
NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
FOUND = ClaimFound(ClaimEntry("card:c1", HolderEntry("r9", 77, "elsewhere", NOW)))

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


def _runstore(held):
    if held:
        elsewhere("r9", ("card:c1",))
    return controller()


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        True,
        FindLiveClaim(LOCATED, ("card:c1",), None),
        ClaimFound(ClaimEntry("card:c1", HolderEntry("r9", 77, "elsewhere", NOW))),
        id="found",
    ),
    pytest.param(False, FindLiveClaim(LOCATED, ("card:c1",), "r1"), ClaimFound(None), id="none"),
    pytest.param(
        False, FindLiveClaim(NOWHERE, ("card:c1",), None), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused",
    ),
])
def test_find_live_claim_result(given, when, then):
    assert _runstore(given).find_live_claim(when) == then


def test_liveness_is_judged_at_the_clocks_now_on_this_host() -> None:
    elsewhere("r9", ("card:c1",))
    fresh = controller()
    found = (
        fresh.find_live_claim(FindLiveClaim(LOCATED, ("card:c1",), "r1")),
        fresh.find_live_claim(FindLiveClaim(LOCATED, ("card:c1",), "r9")),
        controller(now=NOW + timedelta(minutes=5)).find_live_claim(FindLiveClaim(LOCATED, ("card:c1",), "r1")),
        fresh.find_live_claim(FindLiveClaim(LOCATED, ("card:c2",), "r1")),
    )
    assert found == (FOUND, ClaimFound(None), ClaimFound(None), ClaimFound(None))
