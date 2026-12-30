"""Use case: give up the place of a wait in the slot line of its class."""
import pytest

from tests.fakes.edges import DATA
from tests.modules.resources.application.host_files import BROKEN, fixed, write_config
from tests.modules.resources.application.wired import controller
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import (
    NEW_PLACE,
    ClaimSlot,
    LeaveLine,
    LineLeft,
    ReleaseSlot,
    SlotGranted,
    SlotReleased,
    SlotWithheld,
)

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""

Apps = dict[str, ResourcesController]
"""The resources controllers of a test by name, each of its own app: one process each, on one machine."""


def gate(place: int | None = None) -> ClaimSlot:
    """A claim of a `gate` slot naming `place`."""
    return ClaimSlot("gate", None, place)


def a_waits() -> Apps:
    """X holds the one `gate` slot; A asked for a new place and was refused for the limit with its place 1."""
    x, a = controller(governed=True), controller(governed=True)
    assert x.claim(gate()) == SlotGranted(1)
    assert a.claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    return {"X": x, "A": a}


def a_asked_nothing() -> Apps:
    """A is a governed controller that asked nothing."""
    return {"A": controller(governed=True)}


def a_waited_and_left() -> Apps:
    """A waited with its place 1 behind X and gave the place up."""
    apps = a_waits()
    assert apps["A"].leave(LeaveLine(1)) == LineLeft()
    return apps


def a_off() -> Apps:
    """A is a controller of the governor off."""
    return {"A": controller(governed=False)}


def a_waits_and_x_releases() -> Apps:
    """A waits with its place 1 and X gave its slot back, so the slot is free."""
    apps = a_waits()
    assert apps["X"].release(ReleaseSlot(1)) == SlotReleased()
    return apps


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"config": fixed(2, 1), "seed": a_waits}, ("A", LeaveLine(1)), LineLeft(),
                 id="a place held is left"),
    pytest.param({"config": fixed(2, 1), "seed": a_asked_nothing}, ("A", LeaveLine(3)), LineLeft(),
                 id="a place never given"),
    pytest.param({"config": fixed(2, 1), "seed": a_waited_and_left}, ("A", LeaveLine(1)), LineLeft(),
                 id="a place left twice"),
    pytest.param({"config": None, "seed": a_off}, ("A", LeaveLine(1)), LineLeft(),
                 id="the governor off"),
    pytest.param({"config": BROKEN, "seed": a_asked_nothing}, ("A", LeaveLine(1)), LineLeft(),
                 id="a broken machine file"),
])
def test_leave_line(given, when, then):
    write_config(given["config"])
    apps = given["seed"]()
    who, cmd = when

    left = apps[who].leave(cmd)

    assert left == then


def test_a_place_left_no_longer_holds_back_the_next_asker():
    write_config(fixed(2, 1))
    apps = a_waits_and_x_releases()

    left = apps["A"].leave(LeaveLine(1))
    after = controller(governed=True).claim(gate(NEW_PLACE))

    assert left == LineLeft()
    assert after == SlotGranted(1)


def test_the_governor_off_leaves_without_a_governor_folder():
    left = controller(governed=False).leave(LeaveLine(1))

    assert left == LineLeft()
    assert not GOVERNOR.exists()


def test_a_place_another_process_holds_by_the_same_number_is_not_left():
    write_config(fixed(2, 1))
    a_waits_and_x_releases()
    b = controller(governed=True)

    left = b.leave(LeaveLine(1))
    after = b.claim(gate(NEW_PLACE))

    assert left == LineLeft()
    assert after == SlotWithheld(1, 0, "line", (), 1)
