"""Use case: claim a slot of a class before a step starts, standing in the slot line of its class."""
import contextlib
import fcntl
import os
from collections.abc import Iterator

import pytest

from tests.fakes.edges import DATA
from tests.modules.resources.application.host_files import fixed, write_config
from tests.modules.resources.application.wired import controller, wired
from unlit.bootstrap.app import App
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import NEW_PLACE, ClaimSlot, ReleaseSlot, SlotGranted, SlotReleased, SlotWithheld

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""

LINE = GOVERNOR / "line"
"""The folder of the slot line."""

GATE_LOCK = GOVERNOR / "slots" / "gate" / "gate.lock"
"""The gate lock of the `gate` class."""

Apps = dict[str, ResourcesController]
"""The resources controllers of a test by name, each of its own app: one process each, on one machine."""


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


def gate(place: int | None = None, ceiling: int | None = None) -> ClaimSlot:
    """A claim of a `gate` slot naming `place`, under the project ceiling `ceiling`."""
    return ClaimSlot("gate", ceiling, place)


def x_holds() -> Apps:
    """X holds the one `gate` slot; A has asked nothing yet."""
    x = controller(governed=True)
    assert x.claim(gate()) == SlotGranted(1)
    return {"X": x, "A": controller(governed=True)}


def a_waits() -> Apps:
    """X holds the one `gate` slot; A asked for a new place and was refused for the limit with its place 1."""
    apps = x_holds()
    assert apps["A"].claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    return apps


def a_waits_and_x_releases() -> Apps:
    """A waits with its place 1 and X gave its slot back, so the slot is free; B has asked nothing yet."""
    apps = a_waits()
    assert apps["X"].release(ReleaseSlot(1)) == SlotReleased()
    return {**apps, "B": controller(governed=True)}


def a_and_b_wait_and_x_releases() -> Apps:
    """A, then B, asked for a new place while X held the one `gate` slot, each refused for the limit with its place 1;
    then X gave the slot back."""
    apps = a_waits()
    b = controller(governed=True)
    assert b.claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    assert apps["X"].release(ReleaseSlot(1)) == SlotReleased()
    return {**apps, "B": b}


def a_took_the_slot_and_gave_it_back() -> Apps:
    """A and B waited behind X; X gave the slot back, A took it with its place 1 and gave it back."""
    apps = a_and_b_wait_and_x_releases()
    assert apps["A"].claim(gate(1)) == SlotGranted(1)
    assert apps["A"].release(ReleaseSlot(1)) == SlotReleased()
    return apps


def two_slots_freed_with_a_and_b_waiting() -> Apps:
    """X held both `gate` slots of a limit of 2 while A, then B, asked for a new place, each refused for the limit
    with its place 1; then X gave both slots back."""
    x = controller(governed=True)
    assert (x.claim(gate()), x.claim(gate())) == (SlotGranted(1), SlotGranted(2))
    apps = {"X": x, "A": controller(governed=True), "B": controller(governed=True)}
    for name in ("A", "B"):
        assert apps[name].claim(gate(NEW_PLACE)) == SlotWithheld(2, 2, "limit", (), 1)
    assert (x.release(ReleaseSlot(1)), x.release(ReleaseSlot(2))) == (SlotReleased(), SlotReleased())
    return apps


def b_refused_twice_for_the_line() -> Apps:
    """A and B waited behind X, X gave the slot back, and B asked twice with its place 1, refused for the line."""
    apps = a_and_b_wait_and_x_releases()
    for _ in range(2):
        assert apps["B"].claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    return apps


def b_refused_for_the_line_the_limit_and_the_line() -> Apps:
    """A and B waited behind X, X gave the slot back; B was refused for the line, X took a slot again and B was
    refused for the limit, X gave it back and B was refused for the line."""
    apps = a_and_b_wait_and_x_releases()
    x, b = apps["X"], apps["B"]
    assert b.claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    assert x.claim(gate()) == SlotGranted(2)
    assert b.claim(gate(1)) == SlotWithheld(1, 1, "limit", (), 1)
    assert x.release(ReleaseSlot(2)) == SlotReleased()
    assert b.claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    return apps


def a_capped_ahead_and_b_refused_twice() -> Apps:
    """With a limit of 2, A holds one `gate` slot and waits with its place 1, refused for its project ceiling of 1; B
    asked for a new place and once more with its place 1, refused for the line both times."""
    a = controller(governed=True)
    assert a.claim(gate()) == SlotGranted(1)
    assert a.claim(gate(NEW_PLACE, ceiling=1)) == SlotWithheld(2, 1, "project ceiling", (), 1)
    b = controller(governed=True)
    assert b.claim(gate(NEW_PLACE)) == SlotWithheld(2, 1, "line", (), 1)
    assert b.claim(gate(1)) == SlotWithheld(2, 1, "line", (), 1)
    return {"A": a, "B": b}


def one_run_waits_twice_and_releases() -> Apps:
    """With a limit of 2, X holds one `gate` slot and two of its asks wait under its project ceiling of 1, with its
    places 1 and 2; then X gave the slot back."""
    x = controller(governed=True)
    assert x.claim(gate()) == SlotGranted(1)
    assert x.claim(gate(NEW_PLACE, ceiling=1)) == SlotWithheld(2, 1, "project ceiling", (), 1)
    assert x.claim(gate(NEW_PLACE, ceiling=1)) == SlotWithheld(2, 1, "project ceiling", (), 2)
    assert x.release(ReleaseSlot(1)) == SlotReleased()
    return {"X": x}


def one_run_waits_twice_and_the_earlier_is_granted() -> Apps:
    """X's two asks waited under its project ceiling of 1 and X gave its slot back; then its place 1 took the slot."""
    apps = one_run_waits_twice_and_releases()
    assert apps["X"].claim(gate(1, ceiling=1)) == SlotGranted(2)
    return apps


def a_lower_limit_ahead_and_b_refused_twice() -> Apps:
    """A read a machine file of one `gate` slot and holds it; the machine file then says 2. A waits with its place 1,
    refused for its limit of 1; B, which read the limit of 2, asked for a new place and once more with its place 1,
    refused for the line both times."""
    a = controller(governed=True)
    assert a.claim(gate()) == SlotGranted(1)
    write_config(fixed(2, 2))
    assert a.claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    b = controller(governed=True)
    assert b.claim(gate(NEW_PLACE)) == SlotWithheld(2, 1, "line", (), 1)
    assert b.claim(gate(1)) == SlotWithheld(2, 1, "line", (), 1)
    return {"A": a, "B": b}


def b_refused_for_the_line_then_busy() -> Apps:
    """A and B waited behind X, X gave the slot back; B was refused for the line, then answered busy while the gate
    lock was held elsewhere."""
    apps = a_and_b_wait_and_x_releases()
    assert apps["B"].claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    with gate_lock_held_elsewhere():
        assert apps["B"].claim(gate(1)) == SlotWithheld(1, -1, "busy", (), 1)
    return apps


def b_refused_for_the_line_busy_and_the_line() -> Apps:
    """B was refused for the line, answered busy, and refused for the line again."""
    apps = b_refused_for_the_line_then_busy()
    assert apps["B"].claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    return apps


def a_waits_and_b_asks_first_while_busy() -> Apps:
    """A waits with its place 1 and the slot is free; B's first ask, for a new place, was answered busy while the gate
    lock was held elsewhere."""
    apps = a_waits_and_x_releases()
    with gate_lock_held_elsewhere():
        assert apps["B"].claim(gate(NEW_PLACE)) == SlotWithheld(1, -1, "busy", (), NEW_PLACE)
    return apps


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"config": fixed(2, 1), "seed": x_holds}, ("A", gate(NEW_PLACE)), SlotWithheld(1, 1, "limit", (), 1),
                 id="a first refused ask takes a place"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits}, ("A", gate(1)), SlotWithheld(1, 1, "limit", (), 1),
                 id="the place is kept from ask to ask"),
    pytest.param({"config": fixed(2, 1), "seed": x_holds}, ("A", gate(7)), SlotWithheld(1, 1, "limit", (), 1),
                 id="a place this process never gave is answered with a new one"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("B", gate(NEW_PLACE)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a newcomer with a slot free stands behind the one who waits"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("A", gate(1)), SlotGranted(1),
                 id="the first in line takes the freed slot"),
    pytest.param({"config": fixed(2, 1), "seed": a_took_the_slot_and_gave_it_back}, ("B", gate(1)), SlotGranted(1),
                 id="a grant gives the place up and the next is first"),
    pytest.param({"config": fixed(2, 2), "seed": two_slots_freed_with_a_and_b_waiting}, ("B", gate(1)),
                 SlotWithheld(2, 0, "line", (), 1),
                 id="with two slots free the second in line still waits for the first"),
    pytest.param({"config": fixed(2, 1), "seed": b_refused_twice_for_the_line}, ("B", gate(1)), SlotGranted(1),
                 id="the one ahead never asks again and the third ask is granted"),
    pytest.param({"config": fixed(2, 1), "seed": b_refused_for_the_line_the_limit_and_the_line}, ("B", gate(1)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a limit refusal between two line refusals starts the count again"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("B", gate()), SlotGranted(1),
                 id="an ask that names no place is not held back by the line"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("B", gate(NEW_PLACE, ceiling=0)),
                 SlotWithheld(1, 0, "project ceiling", (), 1),
                 id="the project ceiling is named before the line"),
    pytest.param({"config": fixed(2, 2), "seed": a_capped_ahead_and_b_refused_twice}, ("B", gate(1)), SlotGranted(1),
                 id="a first in line at its project ceiling: another run's step yields after two asks"),
    pytest.param({"config": fixed(2, 2), "seed": one_run_waits_twice_and_releases}, ("X", gate(2, ceiling=1)),
                 SlotWithheld(2, 0, "line", (), 2),
                 id="inside one run the earlier step gets the run's free slot"),
    pytest.param({"config": fixed(2, 2), "seed": one_run_waits_twice_and_the_earlier_is_granted},
                 ("X", gate(2, ceiling=1)), SlotWithheld(2, 1, "project ceiling", (), 2),
                 id="inside one run the later step reads the project ceiling once the earlier holds the slot"),
    pytest.param({"config": fixed(2, 1), "seed": a_lower_limit_ahead_and_b_refused_twice}, ("B", gate(1)),
                 SlotGranted(1),
                 id="a first in line with a lower limit: the step behind yields after two asks"),
    pytest.param({"config": fixed(2, 1), "seed": b_refused_for_the_line_then_busy}, ("B", gate(1)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a busy gate lock keeps the place and counts nothing"),
    pytest.param({"config": fixed(2, 1), "seed": b_refused_for_the_line_busy_and_the_line}, ("B", gate(1)),
                 SlotGranted(1),
                 id="after a busy ask the line still yields after two line refusals"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_b_asks_first_while_busy}, ("B", gate(NEW_PLACE)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a busy first ask takes no place"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("B", gate(5)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a place this process never had is a new place"),
])
def test_claim_slot_in_line(given, when, then):
    write_config(given["config"])
    apps = given["seed"]()
    who, claim = when

    claimed = apps[who].claim(claim)

    assert claimed == then


def test_an_ask_that_names_no_place_makes_no_line_folder():
    write_config(fixed(2, 1))
    apps = x_holds()

    withheld = apps["A"].claim(gate())

    assert (withheld, withheld.place) == (SlotWithheld(1, 1, "limit"), None)
    assert not LINE.exists()


def test_the_governor_off_makes_no_line_folder_for_a_named_place():
    claimed = controller(governed=False).claim(gate(NEW_PLACE))

    assert claimed == SlotGranted(0)
    assert not LINE.exists()


def test_a_busy_ask_keeps_the_place_it_named():
    write_config(fixed(2, 1))
    apps = a_waits()

    with gate_lock_held_elsewhere():
        named, new = apps["A"].claim(gate(1)), apps["A"].claim(gate(NEW_PLACE))

    assert (named, new) == (SlotWithheld(1, -1, "busy", (), 1), SlotWithheld(1, -1, "busy", (), NEW_PLACE))


class SlotsBroke(Exception):
    """An error of the test's own, raised by the slots after they decided a claim."""


def slots_that_break_after_deciding(app: App, monkeypatch: pytest.MonkeyPatch) -> SlotsBroke:
    """Make the slots port of `app` decide each claim as it does and then raise the error answered."""
    broken = SlotsBroke("the slots broke after deciding")
    slots = app.ports.resources.slots
    claim = slots.claim

    def decided_then_broke(kind, span, decide):
        claim(kind, span, decide)
        raise broken

    monkeypatch.setattr(slots, "claim", decided_then_broke)
    return broken


def test_a_line_that_cannot_be_read_decides_as_without_a_line_and_says_so():
    write_config(fixed(2, 1))
    GOVERNOR.mkdir(parents=True)
    LINE.write_text("not a folder", encoding="utf-8")
    x, a = controller(governed=True), controller(governed=True)
    assert x.claim(gate(NEW_PLACE)) == SlotGranted(1)

    withheld = a.claim(gate(NEW_PLACE))
    unnamed = a.claim(gate())
    assert x.release(ReleaseSlot(1)) == SlotReleased()
    granted = a.claim(gate(withheld.place))

    assert isinstance(withheld, SlotWithheld)
    assert (withheld.limit, withheld.running, withheld.place) == (1, 1, 1)
    assert withheld.reason.startswith("limit; line fault: ")
    assert unnamed == SlotWithheld(1, 1, "limit")
    assert granted == SlotGranted(1)


def test_a_claim_that_fails_after_its_refusal_leaves_no_place_behind(monkeypatch):
    write_config(fixed(2, 1))
    x, a = wired(governed=True), wired(governed=True)
    assert x.resources.claim(gate()) == SlotGranted(1)
    broken = slots_that_break_after_deciding(a, monkeypatch)

    with pytest.raises(SlotsBroke) as raised:
        a.resources.claim(gate(NEW_PLACE))
    assert x.resources.release(ReleaseSlot(1)) == SlotReleased()
    after = controller(governed=True).claim(gate(NEW_PLACE))

    assert raised.value is broken
    assert after == SlotGranted(1)


def test_a_claim_that_fails_keeps_the_place_it_named(monkeypatch):
    write_config(fixed(2, 1))
    x, a = wired(governed=True), wired(governed=True)
    assert x.resources.claim(gate()) == SlotGranted(1)
    assert a.resources.claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    slots_that_break_after_deciding(a, monkeypatch)

    with pytest.raises(SlotsBroke):
        a.resources.claim(gate(1))
    assert x.resources.release(ReleaseSlot(1)) == SlotReleased()
    after = controller(governed=True).claim(gate(NEW_PLACE))

    assert after == SlotWithheld(1, 0, "line", (), 1)
