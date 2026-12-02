import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.modules.runstore.domain.lease_row import ClaimRow, ControlRow, LeaseRow, LeaseTake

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
