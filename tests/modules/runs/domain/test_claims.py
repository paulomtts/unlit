import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.modules.runs.domain.claims import LeaseHolder

BEAT = datetime(2026, 9, 30, 8, 0, 0, tzinfo=UTC)


@pytest.mark.parametrize("field", ["run_id", "pid", "host", "heartbeat_at"])
def test_a_lease_holder_is_frozen_and_equal_by_value(field):
    holder = LeaseHolder(run_id="r2", pid=4242, host="box", heartbeat_at=BEAT)

    assert (holder, holder == LeaseHolder("r2", 4242, "box", BEAT.replace(hour=9))) == (
        LeaseHolder("r2", 4242, "box", BEAT), False,
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(holder, field, None)
