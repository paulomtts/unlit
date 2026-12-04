from typing import get_args

import pytest

from unlit.kernel.logic.canceled import CANCELED, LEGACY_CANCELED
from unlit.modules.runs.application.logic.milestone_status import milestone_status
from unlit.modules.runs.domain.models import BoardStatus


@pytest.mark.parametrize("payload, status", [
    pytest.param({"done": True, "run_id": "r"}, "done", id="done"),
    pytest.param({"escalated": True, "run_id": "r"}, "escalated", id="escalated"),
    pytest.param({"escalated": True, "control": "pause", "run_id": "r"}, "escalated", id="a paused escalation"),
    pytest.param({"paused": True, "run_id": "r", "resume": "unlit resume r"}, "stopped", id="paused"),
    pytest.param({"canceled": True, "run_id": "r"}, "canceled", id="canceled"),
    pytest.param({"run_id": "r"}, "escalated", id="any other shape"),
])
def test_a_milestone_payload_reads_as_its_board_status(payload, status):
    assert milestone_status(payload) == status


@pytest.mark.parametrize("payload, status", [
    pytest.param({"canceled": True, "run_id": "r"}, "canceled", id="the canceled key"),
    pytest.param({"cancelled": True, "run_id": "r"}, "canceled", id="the legacy key"),
    pytest.param({"cancelled": False, "canceled": True, "run_id": "r"}, "canceled", id="the legacy key false, the other true"),
    pytest.param({"canceled": True, "escalated": True, "run_id": "r"}, "canceled", id="a cancel over an escalation"),
    pytest.param({"canceled": True, "paused": True, "run_id": "r"}, "canceled", id="a cancel over a pause"),
    pytest.param({"done": True, "canceled": True, "run_id": "r"}, "done", id="done over a cancel"),
    pytest.param({"canceled": False, "paused": True, "run_id": "r"}, "stopped", id="a false cancel leaves the pause"),
    pytest.param({"canceled": "yes", "run_id": "r"}, "escalated", id="a truthy value that is not True"),
])
def test_either_cancel_key_reads_as_canceled(payload, status):
    assert milestone_status(payload) == status


def test_the_legacy_spelling_is_never_returned():
    statuses = get_args(BoardStatus)

    assert (CANCELED in statuses, LEGACY_CANCELED in statuses, milestone_status({"cancelled": True})) == (True, False, CANCELED)
