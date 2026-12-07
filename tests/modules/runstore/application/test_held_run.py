"""Use cases on an open hold: release, hand off, takeover, holder, controls."""
import asyncio
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_run_holds import FakeRunHolds
from tests.modules.runstore.application.helpers import controller
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.contract import (
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    ControlsApplied,
    HandOffRun,
    HolderEntry,
    ReleaseHandedOff,
    ReleaseRun,
    SetLeaseHolder,
    ShowTakeover,
    TakeoverShown,
)
from unlit.modules.runstore.domain.lease_row import LeaseRow

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
GIVEN = Path("~/repo")
ROOT = Path("/home/me/repo")


def a_controller(holds: FakeRunHolds):
    return controller(folders=FakeRepoFolders({GIVEN: ROOT}, {ROOT}), holds=holds)


def test_release_run_releases_the_hold_as_asked() -> None:
    holds = FakeRunHolds()
    result = a_controller(holds).release_run(ReleaseRun("t1", failed=True))
    assert (result, holds.called("release")) == (Applied(), [("t1", True)])


def test_hand_off_run_hands_the_hold_off() -> None:
    holds = FakeRunHolds()
    assert (a_controller(holds).hand_off_run(HandOffRun("t1")), holds.called("hand_off")) == (Applied(), [("t1",)])


@pytest.mark.parametrize("given, then", [
    pytest.param(FakeRunHolds(), TakeoverShown(None), id="free"),
    pytest.param(
        FakeRunHolds({"took_over": LeaseRow("r1", "t0", 41, "box", AT, AT, True)}),
        TakeoverShown(HolderEntry("r1", 41, "box", AT)),
        id="displaced",
    ),
])
def test_show_takeover_result(given, then) -> None:
    assert a_controller(given).show_takeover(ShowTakeover("t1")) == then


def test_set_lease_holder_names_the_pid_in_the_located_repository() -> None:
    holds = FakeRunHolds()
    result = a_controller(holds).set_lease_holder(SetLeaseHolder(GIVEN, "r1", "t1", 4242))
    assert (result, holds.called("set_holder")) == (Applied(), [(ROOT, "r1", "t1", 4242)])


def test_release_handed_off_releases_in_the_located_repository() -> None:
    holds = FakeRunHolds()
    result = a_controller(holds).release_handed_off(ReleaseHandedOff(GIVEN, "r1", "t1"))
    assert (result, holds.called("release_handed_off")) == (Applied(), [(ROOT, "r1", "t1")])


def test_apply_controls_answers_the_works_value() -> None:
    holds = FakeRunHolds()
    stop = StopSignal()

    def work() -> int:
        return 7

    result = a_controller(holds).apply_controls(ApplyControls("t1", work, stop))
    assert (result, holds.called("controlled")) == (ControlsApplied(7), [("t1", work, stop)])


def test_apply_controls_async_answers_the_works_value() -> None:
    async def work() -> int:
        return 8

    result = asyncio.run(a_controller(FakeRunHolds()).apply_controls_async(ApplyControlsAsync("t1", work(), StopSignal())))
    assert result == ControlsApplied(8)
