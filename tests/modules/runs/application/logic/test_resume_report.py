from datetime import UTC, datetime

import pytest

from unlit.modules.runs.application.logic.resume_report import with_resume
from unlit.modules.runs.domain.claims import LeaseHolder

DISPLACED = LeaseHolder(run_id="r1", pid=4242, host="box", heartbeat_at=datetime(2026, 9, 30, 7, 59, tzinfo=UTC))


def test_a_fresh_run_leaves_the_payload_as_it_is():
    payload = {"done": True, "warnings": []}

    answer = with_resume(payload, resumed=False, took_over=DISPLACED)

    assert (answer is payload, list(answer.items())) == (True, [("done", True), ("warnings", [])])


@pytest.mark.parametrize("took_over, added", [
    pytest.param(None, [("resumed", True)], id="a-free-lease"),
    pytest.param(DISPLACED, [
        ("resumed", True), ("took_over", {"pid": 4242, "host": "box", "heartbeat_at": "2026-09-30T07:59:00+00:00"}),
    ], id="a-dead-lease-taken-over"),
])
def test_a_resume_adds_resumed_and_the_lease_it_took_over_after_the_payloads_keys(took_over, added):
    payload = {"done": True, "warnings": []}

    answer = with_resume(payload, resumed=True, took_over=took_over)

    assert (answer is payload, list(answer.items())) == (True, [("done", True), ("warnings", []), *added])
