"""Use case: give back the slot of a step that ended."""
import pytest

from tests.fakes.edges import DATA
from tests.modules.resources.application.host_files import fixed, write_config
from tests.modules.resources.application.wired import controller
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import ClaimSlot, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""


def nothing(resources: ResourcesController) -> None:
    """Claim nothing before the release of the test."""


def one_gate_claim(resources: ResourcesController) -> None:
    """Claim one `gate` slot."""
    resources.claim(ClaimSlot("gate"))


def released_then_claimed_again(resources: ResourcesController) -> None:
    """Claim one `gate` slot (hold 1), give it back, and claim another (hold 2)."""
    resources.release(ReleaseSlot(resources.claim(ClaimSlot("gate")).hold))
    resources.claim(ClaimSlot("gate"))


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": one_gate_claim}, ReleaseSlot(1), SlotReleased(),
                 id="a held slot is released"),
    pytest.param({"governed": True, "config": fixed(2, 1)}, ReleaseSlot(7), SlotUnknown(7),
                 id="an unknown hold"),
    pytest.param({"governed": False, "config": None, "seed": one_gate_claim}, ReleaseSlot(0), SlotReleased(),
                 id="the hold of the governor off"),
    pytest.param({"governed": False, "config": None}, ReleaseSlot(7), SlotUnknown(7),
                 id="a hold the governor off never gave is unknown"),
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": released_then_claimed_again}, ReleaseSlot(1),
                 SlotUnknown(1),
                 id="a hold released twice is unknown the second time"),
])
def test_release_slot(given, when, then):
    write_config(given["config"])
    resources = controller(governed=given["governed"])
    given.get("seed", nothing)(resources)

    assert resources.release(when) == then


def test_a_hold_released_twice_frees_no_slot_of_a_later_claim():
    write_config(fixed(2, 1))
    resources = controller(governed=True)
    released_then_claimed_again(resources)

    assert resources.release(ReleaseSlot(1)) == SlotUnknown(1)
    assert resources.claim(ClaimSlot("gate")) == SlotWithheld(1, 1, "limit")


def test_a_released_slot_is_free_for_the_next_claim():
    write_config(fixed(2, 1))
    resources = controller(governed=True)
    one_gate_claim(resources)

    assert resources.release(ReleaseSlot(1)) == SlotReleased()
    assert resources.claim(ClaimSlot("gate")) == SlotGranted(2)


def test_the_governor_off_releases_without_a_governor_folder():
    resources = controller(governed=False)
    one_gate_claim(resources)

    assert resources.release(ReleaseSlot(0)) == SlotReleased()
    assert not GOVERNOR.exists()
