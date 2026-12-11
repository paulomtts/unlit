"""Use case: hand a body to a child in its own session, its log opened first."""
from unittest.mock import ANY

import pytest

from tests.fakes.edges import DATA
from tests.fakes.fake_detacher import FakeDetacher
from tests.modules.harness.application.wired import on_disk, wired
from unlit.modules.harness.contract import Detach, Detached, DetachRefused, Spawned

LOG = DATA / "unlit" / "runs" / "R" / "run.log"
OPENED = {"run.log": ("", 0o600)}
EARLIER = "earlier\n"


def engine() -> None:
    """Stands in for the engine the child runs; the fake never runs it."""


def folder_made() -> None:
    LOG.parent.mkdir(parents=True)


def a_log_was_written() -> None:
    LOG.parent.mkdir(parents=True)
    LOG.write_text(EARLIER)
    LOG.chmod(0o600)


def nothing_made() -> None:
    return None


@pytest.mark.parametrize("given, edges, when, then, spawns, left", [
    pytest.param(
        a_log_was_written, {}, Detach(engine, LOG), Detached(Spawned(4242, ANY, ANY)), [(engine, LOG)],
        {"run.log": (EARLIER, 0o600)}, id="detached",
    ),
    pytest.param(
        nothing_made, {}, Detach(engine, LOG),
        DetachRefused("FileNotFoundError", f"[Errno 2] No such file or directory: '{LOG}'"), [], None, id="refused-open",
    ),
    pytest.param(
        folder_made, {"detacher": FakeDetacher(refusal=OSError(11, "Resource temporarily unavailable"))}, Detach(engine, LOG),
        DetachRefused("BlockingIOError", "[Errno 11] Resource temporarily unavailable"), [(engine, LOG)], OPENED,
        id="refused-fork",
    ),
])
def test_detach_result(given, edges, when, then, spawns, left):
    given()
    w = wired(**edges)
    result = w.harness.detach(when)
    assert (result, w.fakes.detacher.spawns, on_disk(LOG.parent)) == (then, spawns, left)


def test_the_spawned_child_is_handed_out_untouched():
    folder_made()
    w = wired()
    result = w.harness.detach(Detach(engine, LOG))
    assert isinstance(result, Detached)
    before = list(w.fakes.detacher.signals)
    result.spawned.go()
    assert (before, w.fakes.detacher.signals, result.spawned.pid) == ([], ["go"], 4242)


def test_an_error_the_controller_does_not_handle_propagates():
    folder_made()
    w = wired(detacher=FakeDetacher(refusal=RuntimeError("boom")))
    with pytest.raises(RuntimeError, match="boom"):
        w.harness.detach(Detach(engine, LOG))
    assert w.fakes.detacher.spawns == [(engine, LOG)]
