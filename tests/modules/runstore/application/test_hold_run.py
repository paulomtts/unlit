"""Use case: hold a run."""
import os

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store, wired
from unlit.modules.runstore.contract import (
    Applied,
    ClaimEntry,
    ClaimFound,
    ClaimHeld,
    FindLiveClaim,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseHeld,
    LeaseShown,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
    ShowLiveLease,
)

LOCATED = REPO / ".." / "repo"
NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
HELD = "a token"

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


def _runstore(seeded, held_by_box, newer):
    if held_by_box is not None:
        elsewhere("r1", held_by_box, host="box", pid=41)
    runstore = controller(runs=[RecordedRunSeed("r1")] if seeded else [], alive={41: True, os.getpid(): True})
    if newer:
        newer_store()
    return runstore


def _hold(given, when):
    runstore = _runstore(*given)
    result = runstore.hold_run(when)
    if isinstance(result, RunHeld):
        runstore.release_run(ReleaseRun(result.token))
        return RunHeld(HELD) if result.token else result
    return result


@pytest.mark.parametrize("given, when, then", [
    pytest.param((True, None, False), HoldRun(LOCATED, "r1", ("card:c1",)), RunHeld(HELD), id="held"),
    pytest.param(
        (False, (), False), HoldRun(LOCATED, "r1"), LeaseHeld(HolderEntry("r1", 41, "box", NOW)), id="lease held",
    ),
    pytest.param(
        (False, ("card:c1",), False),
        HoldRun(LOCATED, "r2", ("card:c1",)),
        ClaimHeld(ClaimEntry("card:c1", HolderEntry("r1", 41, "box", NOW))),
        id="claim held",
    ),
    pytest.param(
        (False, None, True), HoldRun(LOCATED, "r1"), HoldRefused("StoreSchemaError", NEWER_REFUSAL), id="refused busy",
    ),
    pytest.param(
        (False, None, False), HoldRun(NOWHERE, "r1"), HoldRefused("RepoDirError", NOT_A_FOLDER), id="refused no folder",
    ),
])
def test_hold_run_result(given, when, then):
    assert _hold(given, when) == then


def test_a_hold_is_taken_in_the_located_repository_with_its_claims_in_order() -> None:
    elsewhere("r9", ("card:c2", "branch:c"))
    runstore = controller(alive={77: True, os.getpid(): True})
    hold = runstore.hold_run(HoldRun(LOCATED, "r1", ("card:c1", "branch:b")))
    assert isinstance(hold, RunHeld), hold
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()
    reader = controller()
    holder = HolderEntry("r1", os.getpid(), HERE, NOW)
    found = tuple(reader.find_live_claim(FindLiveClaim(REPO, (key,), None)) for key in ("card:c1", "branch:b"))
    nine = HolderEntry("r9", 77, "elsewhere", NOW)
    asked = (
        runstore.hold_run(HoldRun(LOCATED, "r2", ("card:c2", "branch:c"))),
        runstore.hold_run(HoldRun(LOCATED, "r2", ("branch:c", "card:c2"))),
    )
    assert (found, reader.show_live_lease(ShowLiveLease(REPO, "r1")), asked) == (
        (ClaimFound(ClaimEntry("card:c1", holder)), ClaimFound(ClaimEntry("branch:b", holder))),
        LeaseShown(holder),
        (ClaimHeld(ClaimEntry("card:c2", nine)), ClaimHeld(ClaimEntry("branch:c", nine))),
    )


def test_a_repository_that_is_no_folder_takes_nothing() -> None:
    runstore = controller()
    refused = runstore.hold_run(HoldRun(NOWHERE, "r1", ("card:c1",)))
    before = (
        runstore.find_live_claim(FindLiveClaim(REPO, ("card:c1",), None)),
        runstore.show_live_lease(ShowLiveLease(REPO, "r1")),
    )
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    try:
        assert (refused, before, type(hold)) == (
            HoldRefused("RepoDirError", NOT_A_FOLDER),
            (ClaimFound(None), LeaseShown(None)),
            RunHeld,
        )
    finally:
        if isinstance(hold, RunHeld):
            runstore.release_run(ReleaseRun(hold.token))
