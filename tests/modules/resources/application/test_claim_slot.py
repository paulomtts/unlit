"""Use case: claim a slot of a class before a step starts."""
import contextlib
import fcntl
import os
from collections.abc import Iterator

import pytest

from tests.fakes.edges import DATA
from tests.modules.resources.application.host_files import BROKEN, CONFIG, fixed, write_config
from tests.modules.resources.application.wired import controller
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import ClaimSlot, ReleaseSlot, SlotGranted, SlotRefused, SlotWithheld

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""

GATE_LOCK = GOVERNOR / "slots" / "gate" / "gate.lock"
"""The gate lock of the `gate` class."""


def nothing(resources: ResourcesController) -> None:
    """Claim nothing before the claim of the test."""


def one_gate_claim(resources: ResourcesController) -> None:
    """Claim one `gate` slot."""
    resources.claim(ClaimSlot("gate"))


def one_gate_claim_released(resources: ResourcesController) -> None:
    """Claim one `gate` slot and give it back."""
    resources.release(ReleaseSlot(resources.claim(ClaimSlot("gate")).hold))


def one_gate_claim_under_a_ceiling_of_one(resources: ResourcesController) -> None:
    """Claim one `gate` slot under a project ceiling of one."""
    resources.claim(ClaimSlot("gate", ceiling=1))


def a_refused_claim_then_the_file_fixed(resources: ResourcesController) -> None:
    """Claim a `gate` slot over the machine file as it is, then write a good machine file."""
    resources.claim(ClaimSlot("gate"))
    write_config(fixed(2, 1))


@contextlib.contextmanager
def gate_lock_held_elsewhere() -> Iterator[None]:
    """Hold the `gate` class's gate lock through a descriptor of the test's own while the block runs."""
    GATE_LOCK.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(GATE_LOCK, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": False, "config": BROKEN}, ClaimSlot("gate"), SlotGranted(0),
                 id="the governor off grants without a file"),
    pytest.param({"governed": True, "config": fixed(2, 1)}, ClaimSlot("gate"), SlotGranted(1),
                 id="the first claim is granted"),
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": one_gate_claim}, ClaimSlot("gate"),
                 SlotWithheld(1, 1, "limit"),
                 id="a claim at the machine's ceiling is withheld"),
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": one_gate_claim_released}, ClaimSlot("gate"),
                 SlotGranted(2),
                 id="a release lets the next claim through"),
    pytest.param({"governed": True, "config": fixed(2, 4), "seed": one_gate_claim_under_a_ceiling_of_one},
                 ClaimSlot("gate", ceiling=1), SlotWithheld(4, 1, "project ceiling"),
                 id="a project ceiling counts this process's own slots"),
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": one_gate_claim_under_a_ceiling_of_one},
                 ClaimSlot("gate", ceiling=1), SlotWithheld(1, 1, "limit"),
                 id="the limit and the project ceiling both reached give the limit"),
    pytest.param({"governed": True, "config": fixed(2, 4)}, ClaimSlot("gate", ceiling=0),
                 SlotWithheld(4, 0, "project ceiling"),
                 id="a project ceiling of zero never grants"),
    pytest.param({"governed": True, "config": fixed(1, 1), "seed": one_gate_claim}, ClaimSlot("agent"),
                 SlotGranted(2),
                 id="the two classes are counted apart"),
    pytest.param({"governed": True, "config": BROKEN}, ClaimSlot("gate"),
                 SlotRefused("MachineConfigError",
                             f'{CONFIG}: resources.gates_max: must be an integer from 1 to 64 or "auto"'),
                 id="a broken machine file refuses the claim"),
    pytest.param({"governed": True, "config": BROKEN, "seed": a_refused_claim_then_the_file_fixed}, ClaimSlot("gate"),
                 SlotGranted(1),
                 id="a fixed machine file is used at the next claim"),
    pytest.param({"governed": True, "config": fixed(2, 1), "around": gate_lock_held_elsewhere}, ClaimSlot("gate"),
                 SlotWithheld(1, -1, "busy"),
                 id="a claim while the gate lock is held elsewhere is busy"),
])
def test_claim_slot(given, when, then):
    write_config(given["config"])
    resources = controller(governed=given["governed"])
    given.get("seed", nothing)(resources)

    with given.get("around", contextlib.nullcontext)():
        claimed = resources.claim(when)

    assert claimed == then


def test_the_governor_off_makes_no_governor_folder():
    write_config(BROKEN)

    assert controller(governed=False).claim(ClaimSlot("gate")) == SlotGranted(0)
    assert not GOVERNOR.exists()


def test_a_broken_machine_file_makes_no_governor_folder():
    write_config(BROKEN)

    assert isinstance(controller(governed=True).claim(ClaimSlot("gate")), SlotRefused)
    assert not GOVERNOR.exists()
