from tests.modules.runs.builders import a_lane_outcome
from unlit.modules.runs.application.logic.escalated_payload import escalated_payload


def test_the_primary_is_named_and_the_rest_are_listed_in_census_order():
    also = a_lane_outcome("escalated", "A", level=2, subtask="a1", failed_phase="review", detail="reviewer found a blocker")
    parked = a_lane_outcome("stopped", "B", level=2, subtask="b2", before_phase="implement")
    primary = a_lane_outcome("escalated", "C", level=2, subtask="c1", failed_phase=None, detail="RuntimeError: boom")
    done = a_lane_outcome("done", "D", level=2, completed=("d1",))
    queued = a_lane_outcome("pending", "E", level=2)
    warnings = ["gate warned"]

    payload = escalated_payload("run-1", "C", [also, parked, primary, done, queued], warnings)

    assert payload == {
        "escalated": True,
        "run_id": "run-1",
        "level": 2,
        "story": "C",
        "subtask": "c1",
        "failed_phase": None,
        "detail": "RuntimeError: boom",
        "warnings": ["gate warned"],
        "also_escalated": [
            {"level": 2, "story": "A", "subtask": "a1", "failed_phase": "review", "detail": "reviewer found a blocker"},
        ],
        "stopped": [{"story": "B", "subtask": "b2", "before_phase": "implement"}],
    }
    assert list(payload) == [
        "escalated", "run_id", "level", "story", "subtask", "failed_phase", "detail", "warnings", "also_escalated", "stopped",
    ]
    assert payload["warnings"] is warnings


def test_a_lone_escalation_has_no_also_escalated_stopped_or_completed_key():
    only = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="verify", detail="red")
    queued = a_lane_outcome("pending", "B")

    payload = escalated_payload("run-1", "A", [only, queued], [])

    assert payload == {
        "escalated": True,
        "run_id": "run-1",
        "level": 0,
        "story": "A",
        "subtask": "a1",
        "failed_phase": "verify",
        "detail": "red",
        "warnings": [],
    }


def test_an_unnamed_primary_falls_back_to_the_first_escalation_in_census_order():
    first = a_lane_outcome("escalated", "A", level=1, subtask="a1", failed_phase="review", detail="x")
    second = a_lane_outcome("escalated", "B", level=1, subtask="b1", failed_phase="verify", detail="y")

    payload = escalated_payload("run-1", None, [first, second], [])

    assert (payload["story"], payload["subtask"]) == ("A", "a1")
    assert payload["also_escalated"] == [{"level": 1, "story": "B", "subtask": "b1", "failed_phase": "verify", "detail": "y"}]


def test_completed_lists_only_the_stopped_lanes_work():
    primary = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="verify", detail="red")
    parked = a_lane_outcome("stopped", "B", subtask="b2", before_phase="plan", completed=("b1",))
    done = a_lane_outcome("done", "D", completed=("d1",))

    payload = escalated_payload("run-1", "A", [primary, parked, done], [])

    assert payload["completed"] == ["b1"]
    assert list(payload)[-2:] == ["stopped", "completed"]


def test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story():
    lane = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="verify", detail="red")
    foreign = a_lane_outcome("escalated", None, level=None, detail="RuntimeError: grafo broke")

    payload = escalated_payload("run-1", None, [lane, foreign], [])

    assert payload["story"] == "A"
    assert payload["also_escalated"] == [
        {"level": None, "story": None, "subtask": None, "failed_phase": None, "detail": "RuntimeError: grafo broke"},
    ]


def test_a_foreign_escalation_alone_is_the_primary():
    queued = a_lane_outcome("pending", "A")
    foreign = a_lane_outcome("escalated", None, level=None, detail="RuntimeError: grafo broke")

    payload = escalated_payload("run-1", None, [queued, foreign], [])

    assert (payload["story"], payload["subtask"], payload["failed_phase"], payload["level"]) == (None, None, None, None)
    assert payload["detail"] == "RuntimeError: grafo broke"


def test_a_primary_story_that_did_not_escalate_falls_back_to_the_first_escalation():
    parked = a_lane_outcome("stopped", "A", subtask="a1", before_phase="plan")
    first = a_lane_outcome("escalated", "B", subtask="b1", failed_phase="review", detail="x")

    payload = escalated_payload("run-1", "A", [parked, first], [])

    assert (payload["story"], payload["subtask"]) == ("B", "b1")
    assert "also_escalated" not in payload
