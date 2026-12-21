"""Use cases on an open hold: release, hand off, takeover, holder, controls."""
import asyncio
import os
from datetime import timedelta

import pytest

from tests.fakes.edges import HERE, NOW, REPO
from tests.modules.runstore.application.wired import controller, wired
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.contract import (
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    ClaimFound,
    ControlsApplied,
    FindLiveClaim,
    HandOffRun,
    HolderEntry,
    HoldRun,
    LeaseShown,
    ReleaseHandedOff,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
    ShowLiveLease,
    ShowTakeover,
    TakeoverShown,
)

LOCATED = REPO / ".." / "repo"
SPENT_IDS = 1000
CLAIM = FindLiveClaim(REPO, ("card:c1",), None)
LEASE = ShowLiveLease(REPO, "r1")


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


def _hold(runstore, claims=()):
    hold = runstore.hold_run(HoldRun(REPO, "r1", claims))
    assert isinstance(hold, RunHeld), hold
    return hold.token


def _held(runstore, step):
    token = _hold(runstore)
    try:
        return step(token)
    finally:
        runstore.release_run(ReleaseRun(token))


def _handed_off(runstore, claims=()):
    token = _hold(runstore, claims)
    assert runstore.hand_off_run(HandOffRun(token)) == Applied()
    assert runstore.release_run(ReleaseRun(token)) == Applied()
    return token


def test_release_run_releases_the_hold_as_asked() -> None:
    runstore = controller()
    token = _hold(runstore, ("card:c1",))
    result = runstore.release_run(ReleaseRun(token, failed=True))
    after = (runstore.show_live_lease(LEASE), runstore.find_live_claim(CLAIM))
    again = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(again, RunHeld), again
    runstore.release_run(ReleaseRun(again.token))
    assert (result, after) == (Applied(), (LeaseShown(None), ClaimFound(None)))


def test_hand_off_run_hands_the_hold_off() -> None:
    runstore = controller()
    token = _hold(runstore)
    result = runstore.hand_off_run(HandOffRun(token))
    runstore.release_run(ReleaseRun(token))
    assert (result, runstore.show_live_lease(LEASE)) == (
        Applied(), LeaseShown(HolderEntry("r1", os.getpid(), HERE, NOW)),
    )


def _takeover(displaced):
    if displaced:
        elsewhere("r1", host="box", pid=41)
        runstore = controller(now=NOW + timedelta(seconds=31), alive={41: True, os.getpid(): True})
    else:
        runstore = controller()
    return _held(runstore, lambda token: runstore.show_takeover(ShowTakeover(token)))


@pytest.mark.parametrize("given, then", [
    pytest.param(False, TakeoverShown(None), id="free"),
    pytest.param(True, TakeoverShown(HolderEntry("r1", 41, "box", NOW)), id="displaced"),
])
def test_show_takeover_result(given, then) -> None:
    assert _takeover(given) == then


def test_set_lease_holder_names_the_pid_in_the_located_repository() -> None:
    runstore = controller(alive={4242: True, os.getpid(): True})
    token = _handed_off(runstore)
    result = runstore.set_lease_holder(SetLeaseHolder(LOCATED, "r1", token, 4242))
    assert (result, runstore.show_live_lease(LEASE)) == (Applied(), LeaseShown(HolderEntry("r1", 4242, HERE, NOW)))


def test_release_handed_off_releases_in_the_located_repository() -> None:
    runstore = controller()
    token = _handed_off(runstore, ("card:c1",))
    result = runstore.release_handed_off(ReleaseHandedOff(LOCATED, "r1", token))
    assert (result, runstore.show_live_lease(LEASE), runstore.find_live_claim(CLAIM)) == (
        Applied(), LeaseShown(None), ClaimFound(None),
    )


def test_apply_controls_answers_the_works_value() -> None:
    runstore = controller()

    def work() -> int:
        return 7

    result = _held(runstore, lambda token: runstore.apply_controls(ApplyControls(token, work, StopSignal())))
    assert result == ControlsApplied(7)


def test_apply_controls_async_answers_the_works_value() -> None:
    async def work() -> int:
        return 8

    runstore = controller()
    result = _held(
        runstore,
        lambda token: asyncio.run(runstore.apply_controls_async(ApplyControlsAsync(token, work(), StopSignal()))),
    )
    assert result == ControlsApplied(8)
