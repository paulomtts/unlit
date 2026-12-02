"""Use case: hand a body to a child in its own session, its log opened first."""
from pathlib import Path
from unittest.mock import ANY, call

import pytest

from tests.fakes.fake_detacher import FakeDetacher
from tests.modules.harness.application.helpers import detach_controller
from unlit.modules.harness.contract import Detach, Detached, DetachRefused, Spawned

LOG = Path("/d/runs/R/run.log")
OPENED = [call(LOG, exclusive=False)]


def engine() -> None:
    """Stands in for the engine the child runs; the fake never runs it."""


@pytest.mark.parametrize("given, when, then, spawns, calls", [
    pytest.param({}, Detach(engine, LOG), Detached(Spawned(4242, ANY, ANY)), [(engine, LOG)], OPENED, id="detached"),
    pytest.param(
        {"open_log": PermissionError("denied")}, Detach(engine, LOG), DetachRefused("PermissionError", "denied"), [], OPENED,
        id="refused-open",
    ),
    pytest.param(
        {"detacher": FakeDetacher(refusal=OSError(11, "Resource temporarily unavailable"))}, Detach(engine, LOG),
        DetachRefused("BlockingIOError", "[Errno 11] Resource temporarily unavailable"), [(engine, LOG)], OPENED,
        id="refused-fork",
    ),
])
def test_detach_result(given, when, then, spawns, calls):
    controller, files, detacher = detach_controller(**given)
    result = controller.detach(when)
    assert (result, detacher.spawns, files.open_log.call_args_list) == (then, spawns, calls)


def test_the_spawned_child_is_handed_out_untouched():
    controller, _, detacher = detach_controller()
    result = controller.detach(Detach(engine, LOG))
    assert isinstance(result, Detached)
    before = list(detacher.signals)
    result.spawned.go()
    assert (before, detacher.signals, result.spawned.pid) == ([], ["go"], 4242)


def test_an_error_the_controller_does_not_handle_propagates():
    controller, _, detacher = detach_controller(open_log=RuntimeError("boom"))
    with pytest.raises(RuntimeError, match="boom"):
        controller.detach(Detach(engine, LOG))
    assert detacher.spawns == []
