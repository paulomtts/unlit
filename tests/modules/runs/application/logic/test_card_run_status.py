import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.card_run_status import card_run_status


def requested(*commands: str) -> StopSignal:
    stop = StopSignal()
    for command in commands:
        stop.request(command)
    return stop


def triggered() -> StopSignal:
    stop = StopSignal()
    stop.trigger("s1")
    return stop


@pytest.mark.parametrize("stop, status, expected", [
    pytest.param(requested(), "done", "done", id="no-request-done"),
    pytest.param(requested(), "escalated", "escalated", id="no-request-escalated"),
    pytest.param(requested(), "stopped", "stopped", id="no-request-stopped"),
    pytest.param(requested("pause"), "done", "done", id="pause-done"),
    pytest.param(requested("pause"), "escalated", "escalated", id="pause-escalated"),
    pytest.param(requested("pause"), "stopped", "stopped", id="pause-stopped"),
    pytest.param(requested("cancel"), "done", "canceled", id="cancel-done"),
    pytest.param(requested("cancel"), "escalated", "canceled", id="cancel-escalated"),
    pytest.param(requested("cancel"), "stopped", "canceled", id="cancel-stopped"),
    pytest.param(triggered(), "escalated", "escalated", id="triggered-with-no-request"),
])
def test_a_cancel_closes_the_run_and_nothing_else_changes_the_walk_s_status(stop, status, expected):
    assert card_run_status(status, stop) == expected
