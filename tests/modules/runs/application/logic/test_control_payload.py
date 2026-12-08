"""Unit: the payload `unlit pause` and `unlit cancel` answer with."""

from datetime import UTC, datetime, timedelta

import pytest

from unlit.modules.runs.application.logic.control_payload import control_payload
from unlit.modules.runs.domain.control_request import ControlRequest

AT = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

EARLIER = AT - timedelta(seconds=3)

KEYS = ["run_id", "command", "effective", "requested_at", "already_requested", "message"]


@pytest.mark.parametrize("asked, payload", [
    pytest.param(
        ControlRequest("pause", "pause", AT, False),
        {"run_id": "r1", "command": "pause", "effective": "pause", "requested_at": AT.isoformat(), "already_requested": False,
         "message": "pause requested for run r1; it parks at its next phase boundary, and `unlit resume r1` continues it"},
        id="new-pause",
    ),
    pytest.param(
        ControlRequest("cancel", "cancel", AT, False),
        {"run_id": "r1", "command": "cancel", "effective": "cancel", "requested_at": AT.isoformat(), "already_requested": False,
         "message": "cancel requested for run r1; it stops at its next phase boundary and cannot be resumed"},
        id="new-cancel",
    ),
    pytest.param(
        ControlRequest("pause", "cancel", EARLIER, True),
        {"run_id": "r1", "command": "pause", "effective": "cancel", "requested_at": EARLIER.isoformat(),
         "already_requested": True, "message": "cancel was already requested for run r1 and covers a pause, so nothing was recorded"},
        id="pause-covered-by-cancel",
    ),
    pytest.param(
        ControlRequest("cancel", "cancel", EARLIER, True),
        {"run_id": "r1", "command": "cancel", "effective": "cancel", "requested_at": EARLIER.isoformat(),
         "already_requested": True, "message": "cancel was already requested for run r1; the effective request is cancel"},
        id="repeated-cancel",
    ),
])
def test_the_payload_names_the_request_and_says_what_happens_next(asked, payload):
    result = control_payload("r1", asked)
    assert (list(result), result) == (KEYS, payload)
