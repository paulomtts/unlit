"""Use case: swap a hold's claims."""
import os
from dataclasses import replace

import pytest

from tests.fakes.edges import HERE, NOW, REPO
from tests.modules.runstore.application.wired import controller, wired
from unlit.modules.runstore.contract import (
    Applied,
    ClaimEntry,
    ClaimFound,
    ClaimHeld,
    ClaimsSwapped,
    FindLiveClaim,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseShown,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
    ShowLiveLease,
    SwapClaims,
)
from unlit.modules.runstore.domain.errors import NoRunOpenError

HELD = "a token"
ME = HolderEntry("r1", os.getpid(), HERE, NOW)
NINE = HolderEntry("r9", 77, "elsewhere", NOW)
NO_RUN_OPEN = HoldRefused("NoRunOpenError", str(NoRunOpenError()))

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


def _found(runstore, *keys):
    return tuple(runstore.find_live_claim(FindLiveClaim(REPO, (key,), None)) for key in keys)


def _held_at_once(runstore, cmd):
    result = runstore.hold_run(cmd)
    if isinstance(result, RunHeld):
        runstore.release_run(ReleaseRun(result.token))
        return RunHeld(HELD)
    return result


def _swap(given, when):
    others, own = given
    if others is not None:
        elsewhere("r9", others)
    runstore = controller(alive={77: True, os.getpid(): True})
    hold = None if own is None else runstore.hold_run(HoldRun(REPO, "r1", own))
    assert hold is None or isinstance(hold, RunHeld), hold
    try:
        return runstore.swap_claims(when if hold is None else replace(when, token=hold.token))
    finally:
        if hold is not None:
            runstore.release_run(ReleaseRun(hold.token))


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        (None, ("card:c1", "branch:b")),
        SwapClaims(HELD, ("card:c2", "branch:b")),
        ClaimsSwapped(),
        id="swapped",
    ),
    pytest.param(
        (("card:c2",), ("card:c1",)),
        SwapClaims(HELD, ("card:c1", "card:c2")),
        ClaimHeld(ClaimEntry("card:c2", NINE)),
        id="claim held",
    ),
    pytest.param(
        (None, None),
        SwapClaims("no such token", ("card:c1",)),
        HoldRefused("NoRunOpenError", str(NoRunOpenError())),
        id="refused",
    ),
])
def test_swap_claims_result(given, when, then):
    assert _swap(given, when) == then


def test_a_swap_replaces_the_claims_and_keeps_the_token() -> None:
    runstore = controller(alive={os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1", "branch:b")))
    assert isinstance(hold, RunHeld), hold
    try:
        swapped = runstore.swap_claims(SwapClaims(hold.token, ("card:c2", "branch:b")))
        found = _found(runstore, "card:c1", "card:c2")
        other = _held_at_once(runstore, HoldRun(REPO, "r2", ("card:c1",)))
    finally:
        released = runstore.release_run(ReleaseRun(hold.token))
    assert (swapped, found, other, released, _found(runstore, "card:c2")) == (
        ClaimsSwapped(),
        (ClaimFound(None), ClaimFound(ClaimEntry("card:c2", ME))),
        RunHeld(HELD),
        Applied(),
        (ClaimFound(None),),
    )


def test_a_held_key_leaves_the_claims_as_they_were() -> None:
    elsewhere("r9", ("card:c2",))
    runstore = controller(alive={77: True, os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    assert isinstance(hold, RunHeld), hold
    try:
        runstore.swap_claims(SwapClaims(hold.token, ("card:c1", "card:c2")))
        found = _found(runstore, "card:c1", "card:c2")
    finally:
        runstore.release_run(ReleaseRun(hold.token))
    assert found == (ClaimFound(ClaimEntry("card:c1", ME)), ClaimFound(ClaimEntry("card:c2", NINE)))


def test_a_swap_of_no_hold_claims_nothing() -> None:
    runstore = controller(alive={os.getpid(): True})
    runstore.swap_claims(SwapClaims("no such token", ("card:c1",)))
    assert _found(runstore, "card:c1") == (ClaimFound(None),)


def test_a_swap_to_the_same_keys_in_another_order_keeps_each_key() -> None:
    runstore = controller(alive={os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1", "branch:b")))
    assert isinstance(hold, RunHeld), hold
    try:
        swapped = runstore.swap_claims(SwapClaims(hold.token, ("branch:b", "card:c1")))
        found = _found(runstore, "card:c1", "branch:b")
    finally:
        released = runstore.release_run(ReleaseRun(hold.token))
    assert (swapped, found, released, _found(runstore, "card:c1", "branch:b")) == (
        ClaimsSwapped(),
        (ClaimFound(ClaimEntry("card:c1", ME)), ClaimFound(ClaimEntry("branch:b", ME))),
        Applied(),
        (ClaimFound(None), ClaimFound(None)),
    )


def test_a_swap_to_no_keys_frees_every_claim_and_keeps_the_lease() -> None:
    runstore = controller(alive={os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1", "branch:b")))
    assert isinstance(hold, RunHeld), hold
    try:
        swapped = runstore.swap_claims(SwapClaims(hold.token, ()))
        found = _found(runstore, "card:c1", "branch:b")
        lease = runstore.show_live_lease(ShowLiveLease(REPO, "r1"))
    finally:
        released = runstore.release_run(ReleaseRun(hold.token))
    assert (swapped, found, lease, released) == (
        ClaimsSwapped(),
        (ClaimFound(None), ClaimFound(None)),
        LeaseShown(ME),
        Applied(),
    )


def test_a_released_token_is_refused_and_claims_nothing() -> None:
    runstore = controller(alive={os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    assert isinstance(hold, RunHeld), hold
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()
    refused = runstore.swap_claims(SwapClaims(hold.token, ("card:c1", "card:c2")))
    assert (refused, _found(runstore, "card:c1", "card:c2")) == (NO_RUN_OPEN, (ClaimFound(None), ClaimFound(None)))


def test_a_key_whose_holder_is_not_live_is_taken_over() -> None:
    machine = {77: False, os.getpid(): True}
    elsewhere("r9", ("card:c2",), host=HERE, pid=77, alive=machine)
    runstore = controller(alive=machine)
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    assert isinstance(hold, RunHeld), hold
    try:
        swapped = runstore.swap_claims(SwapClaims(hold.token, ("card:c1", "card:c2")))
        found = _found(runstore, "card:c1", "card:c2")
    finally:
        runstore.release_run(ReleaseRun(hold.token))
    assert (swapped, found) == (
        ClaimsSwapped(),
        (ClaimFound(ClaimEntry("card:c1", ME)), ClaimFound(ClaimEntry("card:c2", ME))),
    )


def test_claim_held_names_the_first_held_key_in_the_order_given() -> None:
    elsewhere("r9", ("card:c2", "card:c3"))
    runstore = controller(alive={77: True, os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    assert isinstance(hold, RunHeld), hold
    try:
        asked = (
            runstore.swap_claims(SwapClaims(hold.token, ("card:c1", "card:c3", "card:c2"))),
            runstore.swap_claims(SwapClaims(hold.token, ("card:c2", "card:c1", "card:c3"))),
        )
        found = _found(runstore, "card:c1")
    finally:
        runstore.release_run(ReleaseRun(hold.token))
    assert (asked, found) == (
        (ClaimHeld(ClaimEntry("card:c3", NINE)), ClaimHeld(ClaimEntry("card:c2", NINE))),
        (ClaimFound(ClaimEntry("card:c1", ME)),),
    )
