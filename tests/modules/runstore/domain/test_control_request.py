"""Unit: which lease a control request is addressed to, which recorded request covers a new one, and which command is
in effect."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from unlit.modules.runstore.domain.control_request import ControlLife, ControlTarget
from unlit.modules.runstore.domain.errors import DeadRunError, NotAcceptingError, NotRunningError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

RUN = "run-c"

LEASE = LeaseRow(
    run_id=RUN, token="life-2", pid=41, host="h", acquired_at=NOW - timedelta(minutes=5),
    heartbeat_at=NOW - timedelta(seconds=5), accepting=True,
)

STALE = replace(LEASE, heartbeat_at=NOW - timedelta(seconds=31))

UNKNOWN = ("UnknownRunError", "run 'run-c' is not in the projection (`unlit runs` lists the ones that are)")

NO_LEASE = (
    "DeadRunError",
    "run run-c is recorded started but no process holds its lease; it is not running, so `unlit resume run-c` picks it"
    " up, or `unlit reset run-c` closes it",
)

DEAD = (
    "DeadRunError",
    "run run-c is not running: its lease is held by pid 41 on h, last heartbeat 31s ago; `unlit resume run-c` picks it"
    " up, or `unlit reset run-c` closes it",
)

CLOSING = ("NotAcceptingError", "run run-c is finishing and no longer accepts pause or cancel; `unlit status run-c` shows how it ends")


def _not_running(status: str) -> tuple[str, str]:
    return (
        "NotRunningError",
        f"run run-c is {status}, not started, so there is nothing to pause; `unlit status run-c` shows it, and"
        " `unlit resume run-c` continues a stopped or escalated run",
    )


def _target(
    *, project_id: int | None = 1, run_project_id: int | None = 1, status: str | None = "started",
    lease: LeaseRow | None = LEASE, live: bool = True,
) -> ControlTarget:
    return ControlTarget(run_id=RUN, project_id=project_id, run_project_id=run_project_id, status=status, lease=lease, live=live)


def _judged(target: ControlTarget) -> LeaseRow | tuple[str, str]:
    try:
        return target.lease_for("pause", now=NOW)
    except (UnknownRunError, NotRunningError, DeadRunError, NotAcceptingError) as error:
        return type(error).__name__, str(error)


def _row(seq: int, command: str) -> ControlRow:
    return ControlRow(run_id=RUN, seq=seq, lease="life-2", command=command, requested_at=NOW + timedelta(seconds=seq), handled_at=None)


@pytest.mark.parametrize("target, judged", [
    pytest.param(_target(status=None, run_project_id=None, lease=None, live=False), UNKNOWN, id="no-run"),
    pytest.param(_target(run_project_id=2), UNKNOWN, id="another-project"),
    pytest.param(_target(project_id=None, run_project_id=2), UNKNOWN, id="unseen-repository"),
    pytest.param(_target(status="stopped"), _not_running("stopped"), id="stopped"),
    pytest.param(_target(status="escalated"), _not_running("escalated"), id="escalated"),
    pytest.param(_target(status="done"), _not_running("done"), id="done"),
    pytest.param(_target(status="canceled"), _not_running("canceled"), id="canceled"),
    pytest.param(_target(lease=None, live=False), NO_LEASE, id="no-lease"),
    pytest.param(_target(lease=STALE, live=False), DEAD, id="dead-lease"),
    pytest.param(_target(lease=replace(STALE, accepting=False), live=False), DEAD, id="dead-lease-with-closed-window"),
    pytest.param(_target(lease=replace(LEASE, accepting=False)), CLOSING, id="closed-window"),
    pytest.param(_target(), LEASE, id="live-accepting"),
])
def test_the_controllable_lease_is_judged_in_c8_order(target, judged):
    assert _judged(target) == judged


@pytest.mark.parametrize("rows, command, covering", [
    pytest.param((_row(0, "pause"),), "pause", _row(0, "pause"), id="pause-after-pause"),
    pytest.param((_row(0, "cancel"),), "pause", _row(0, "cancel"), id="pause-after-cancel"),
    pytest.param((_row(0, "pause"),), "cancel", None, id="cancel-after-pause"),
    pytest.param((_row(0, "cancel"),), "cancel", _row(0, "cancel"), id="cancel-after-cancel"),
    pytest.param((), "pause", None, id="nothing-recorded"),
    pytest.param((_row(0, "pause"), _row(1, "cancel"), _row(2, "cancel")), "cancel", _row(1, "cancel"), id="first-covering"),
])
def test_a_pause_is_covered_by_a_pause_or_a_cancel_and_a_cancel_only_by_a_cancel(rows, command, covering):
    assert ControlLife(rows).covering(command) == covering


@pytest.mark.parametrize("rows, effective", [
    pytest.param((_row(0, "pause"),), "pause", id="pause-only"),
    pytest.param((_row(0, "pause"), _row(1, "cancel")), "cancel", id="pause-then-cancel"),
    pytest.param((_row(0, "cancel"),), "cancel", id="cancel-only"),
])
def test_cancel_beats_pause_in_the_effective_command(rows, effective):
    assert ControlLife(rows).effective() == effective
