import dataclasses
from datetime import UTC, datetime, timedelta

import pytest

from unlit.modules.runstore.domain.lease_row import LEASE_STALE_SECONDS, ClaimRow, ControlRow, LeaseRow, LeaseTake

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

_LEASE = LeaseRow(run_id="run-a", token="t1", pid=7, host="h2", acquired_at=NOW, heartbeat_at=NOW, accepting=True)


@pytest.mark.parametrize("row", [
    pytest.param(_LEASE, id="lease-row"),
    pytest.param(ClaimRow(key="k1", run_id="run-a", token="t1", claimed_at=NOW), id="claim-row"),
    pytest.param(
        ControlRow(run_id="run-a", seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=None),
        id="control-row",
    ),
    pytest.param(LeaseTake(lease=_LEASE, displaced=None), id="lease-take"),
])
def test_the_rows_are_frozen(row: object):
    first = dataclasses.fields(row)[0].name
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(row, first, None)


def test_rows_with_equal_fields_are_equal():
    first, second = dataclasses.replace(_LEASE), dataclasses.replace(_LEASE)
    closed = dataclasses.replace(second, accepting=False)
    takes = (LeaseTake(lease=first, displaced=None), LeaseTake(lease=second, displaced=None))
    assert (first is second, first == second, takes[0] == takes[1], first == closed) == (False, True, True, False)


def _after(seconds: float) -> datetime:
    return NOW + timedelta(seconds=seconds)


@pytest.mark.parametrize("heartbeat_at, now, host, pid_alive, stale_after, live", [
    pytest.param(NOW, _after(10), "build-box", True, LEASE_STALE_SECONDS, True, id="fresh-same-host-live-pid"),
    pytest.param(NOW, _after(30), "build-box", True, LEASE_STALE_SECONDS, True, id="at-the-boundary"),
    pytest.param(NOW, _after(30.001), "build-box", True, LEASE_STALE_SECONDS, False, id="just-past-the-boundary"),
    pytest.param(NOW, _after(5), "build-box", True, 4.0, False, id="a-shorter-stale-after"),
    pytest.param(NOW, _after(1), "build-box", False, LEASE_STALE_SECONDS, False, id="same-host-dead-pid"),
    pytest.param(NOW, _after(1), "other-box", False, LEASE_STALE_SECONDS, True, id="other-host-dead-pid"),
    pytest.param(NOW, _after(31), "other-box", False, LEASE_STALE_SECONDS, False, id="other-host-stale"),
])
def test_is_live(heartbeat_at, now, host, pid_alive, stale_after, live):
    row = dataclasses.replace(_LEASE, host=host, heartbeat_at=heartbeat_at)
    assert row.is_live(now=now, here="build-box", pid_alive=pid_alive, stale_after=stale_after) is live


def test_lease_stale_seconds_is_thirty():
    assert LEASE_STALE_SECONDS == 30.0


def test_claim_keys():
    assert (ClaimRow.card_claim("a1"), ClaimRow.branch_claim("m10/x")) == ("card:a1", "branch:m10/x")
