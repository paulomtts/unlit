"""Use case: ask the process that holds a run to stop it at its next phase boundary and close it for good."""

import contextlib
import os
from collections.abc import Iterator

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runs.application.wired import RunSeed, Wired, wired
from tests.modules.runs.builders import a_milestone_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.contract import CancelRun, ControlRefused, ControlRequested

RUN = "r1"

NOWHERE = SANDBOX / "nowhere"

UNKNOWN = "run 'r1' is not in the projection (`unlit runs` lists the ones that are)"

NOT_RUNNING = (
    "run r1 is done, not started, so there is nothing to cancel; `unlit status r1` shows it, and `unlit resume r1`"
    " continues a stopped or escalated run"
)

DEAD = (
    f"run r1 is not running: its lease is held by pid {os.getpid()} on {HERE}, last heartbeat 31s ago; `unlit resume r1`"
    " picks it up, or `unlit reset r1` closes it"
)

CLOSING = "run r1 is finishing and no longer accepts pause or cancel; `unlit status r1` shows how it ends"

REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"

REQUESTED = "cancel requested for run r1; it stops at its next phase boundary and cannot be resumed"


def recorded(status: str) -> RunSeed:
    return RunSeed(a_milestone_run(RUN, status=status).model_copy(update={"repo_dir": REPO}))


@contextlib.contextmanager
def as_recorded(w: Wired) -> Iterator[None]:
    yield


@contextlib.contextmanager
def held(w: Wired) -> Iterator[None]:
    with w.app.ports.runs.records.hold(RUN, ()):
        yield


@contextlib.contextmanager
def held_after_a_cancel_3s_ago(w: Wired) -> Iterator[None]:
    with held(w):
        w.runs.cancel(CancelRun(RUN, REPO))
        w.fakes.clock.advance(3)
        yield


@contextlib.contextmanager
def handed_off_and_silent_for_31s(w: Wired) -> Iterator[None]:
    records = w.app.ports.runs.records
    with records.hold(RUN, ()) as token:
        records.hand_off(token)
    w.fakes.clock.advance(31)
    yield


@contextlib.contextmanager
def held_with_its_window_closed(w: Wired) -> Iterator[None]:
    records = w.app.ports.runs.records
    with records.hold(RUN, ()) as token:
        records.controlled(lambda: None, token=token, stop=StopSignal())
        yield


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ([recorded("started")], held), CancelRun(RUN, REPO),
        ControlRequested({
            "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
            "already_requested": False, "message": REQUESTED,
        }),
        id="requested",
    ),
    pytest.param(
        ([recorded("started")], held_after_a_cancel_3s_ago), CancelRun(RUN, REPO),
        ControlRequested({
            "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
            "already_requested": True, "message": "cancel was already requested for run r1; the effective request is cancel",
        }),
        id="already-requested",
    ),
    pytest.param(([], as_recorded), CancelRun(RUN, REPO), ControlRefused("UnknownRunError", UNKNOWN), id="unknown-run"),
    pytest.param(
        ([recorded("done")], as_recorded), CancelRun(RUN, REPO), ControlRefused("NotRunningError", NOT_RUNNING), id="not-running",
    ),
    pytest.param(
        ([recorded("started")], handed_off_and_silent_for_31s), CancelRun(RUN, REPO), ControlRefused("DeadRunError", DEAD),
        id="dead-run",
    ),
    pytest.param(
        ([recorded("started")], held_with_its_window_closed), CancelRun(RUN, REPO), ControlRefused("NotAcceptingError", CLOSING),
        id="not-accepting",
    ),
    pytest.param(([], as_recorded), CancelRun(RUN, NOWHERE), ControlRefused("RepoDirError", REPO_DIR), id="repo-dir"),
])
def test_cancel(given, when, then):
    runs, state = given
    w = wired(recorded=runs)
    with state(w):
        assert w.runs.cancel(when) == then


def test_a_cancel_asks_the_records_once_with_the_run_and_the_folder_as_given():
    w = wired(recorded=[recorded("started")])
    folder = REPO.relative_to(SANDBOX)

    with held(w), contextlib.chdir(SANDBOX):
        first = w.runs.cancel(CancelRun(RUN, folder))
        w.fakes.clock.advance(2)
        second = w.runs.cancel(CancelRun(RUN, folder))

    assert first == ControlRequested({
        "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
        "already_requested": False, "message": REQUESTED,
    })
    assert second == ControlRequested({
        "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
        "already_requested": True, "message": "cancel was already requested for run r1; the effective request is cancel",
    })
