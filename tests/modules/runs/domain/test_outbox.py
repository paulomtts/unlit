import dataclasses

import pytest

from unlit.modules.runs.domain.outbox import FailureCount, PendingComment


@pytest.mark.parametrize("attempts, limit, abandoned", [
    pytest.param(0, 3, False, id="no failure is not abandoned"),
    pytest.param(2, 3, False, id="one below the limit is not abandoned"),
    pytest.param(3, 3, True, id="the limit abandons"),
    pytest.param(4, 3, True, id="past the limit stays abandoned"),
])
def test_a_failure_count_is_abandoned_from_its_limit(attempts, limit, abandoned):
    assert FailureCount(attempts=attempts, limit=limit).abandoned is abandoned


def test_a_failure_count_is_frozen():
    count = FailureCount(attempts=1, limit=3)
    with pytest.raises(dataclasses.FrozenInstanceError):
        count.attempts = 2
    assert count == FailureCount(attempts=1, limit=3)


def test_a_pending_comment_is_frozen():
    pending = PendingComment(run_id="r1", card_id="card-a", key="r1/card-a/done", body="b", failed_attempts=0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        pending.body = "x"
    assert pending == PendingComment(run_id="r1", card_id="card-a", key="r1/card-a/done", body="b", failed_attempts=0)
