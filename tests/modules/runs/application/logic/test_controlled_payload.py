from dataclasses import replace

import pytest

from tests.modules.runs.builders import a_lane_outcome
from unlit.modules.runs.application.logic.controlled_payload import controlled_payload

PARKED = a_lane_outcome("stopped", "A", subtask="a1", before_phase="plan")


def test_a_pause_lists_stopped_completed_pending_and_the_resume_hint():
    parked = a_lane_outcome("stopped", "A", subtask="a2", before_phase="implement", completed=("a1",))
    finished = a_lane_outcome("done", "B", completed=("b1", "b2"))
    between = a_lane_outcome("stopped", "C", level=1, subtask="c1")
    queued = a_lane_outcome("pending", "D", level=1)
    warnings = ["gate warned"]

    payload = controlled_payload("run-1", "pause", [parked, finished, between, queued], warnings)

    assert payload == {
        "paused": True,
        "run_id": "run-1",
        "stopped": [
            {"story": "A", "subtask": "a2", "before_phase": "implement"},
            {"story": "C", "subtask": "c1", "before_phase": None},
        ],
        "completed": ["a1", "b1", "b2"],
        "pending": ["D"],
        "warnings": ["gate warned"],
        "resume": "unlit resume run-1",
    }
    assert list(payload) == ["paused", "run_id", "stopped", "completed", "pending", "warnings", "resume"]
    assert payload["warnings"] is warnings


def test_a_cancel_lists_escalations_primary_first_and_has_no_resume_hint():
    first = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="review", detail="x")
    parked = a_lane_outcome("stopped", "B", subtask="b1", before_phase="implement")
    primary = a_lane_outcome("escalated", "C", subtask="c1", failed_phase="verify", detail="y", primary=True)

    payload = controlled_payload("run-1", "cancel", [first, parked, primary], [])

    assert payload == {
        "canceled": True,
        "run_id": "run-1",
        "stopped": [{"story": "B", "subtask": "b1", "before_phase": "implement"}],
        "completed": [],
        "pending": [],
        "warnings": [],
        "escalations": [
            {"level": 0, "story": "C", "subtask": "c1", "failed_phase": "verify", "detail": "y"},
            {"level": 0, "story": "A", "subtask": "a1", "failed_phase": "review", "detail": "x"},
        ],
    }
    assert list(payload) == ["canceled", "run_id", "stopped", "completed", "pending", "warnings", "escalations"]


def test_an_unmarked_cancel_leads_with_the_first_escalation():
    first = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="review", detail="x")
    primary = a_lane_outcome("escalated", "C", subtask="c1", failed_phase="verify", detail="y", primary=True)

    payload = controlled_payload("run-1", "cancel", [first, replace(primary, primary=False)], [])

    assert [row["story"] for row in payload["escalations"]] == ["A", "C"]


@pytest.mark.parametrize("command, absent, present", [
    pytest.param("pause", ("escalated", "failed_phase"), "paused", id="a pause has no escalated or failed phase key"),
    pytest.param("cancel", ("escalated", "failed_phase"), "canceled", id="a cancel has no escalated or failed phase key"),
    pytest.param("cancel", ("escalations",), "canceled", id="a cancel with no escalation has no escalations key"),
    pytest.param("cancel", ("resume", "paused"), "canceled", id="a cancel has no resume and no paused key"),
    pytest.param("cancel", ("cancelled",), "canceled", id="a cancel is spelled canceled"),
    pytest.param("pause", ("canceled", "cancelled"), "paused", id="a pause has no canceled key"),
])
def test_a_control_payload(command, absent, present):
    payload = controlled_payload("run-1", command, [PARKED], [])

    assert payload[present] is True
    assert [key for key in absent if key in payload] == []


def test_a_cancel_payload_leads_with_the_canceled_status():
    payload = controlled_payload("run-1", "cancel", [PARKED], [])

    assert next(iter(payload)) == "canceled"
    assert payload["canceled"] is True


def test_a_pause_never_lists_escalations():
    escalated = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="review", detail="x", primary=True)

    payload = controlled_payload("run-1", "pause", [escalated, PARKED], [])

    assert "escalations" not in payload
    assert payload["resume"] == "unlit resume run-1"
