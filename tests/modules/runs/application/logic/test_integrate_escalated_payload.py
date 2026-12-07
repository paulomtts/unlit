from unlit.modules.runs.application.logic.integrate_escalated_payload import integrate_escalated_payload
from unlit.modules.runs.domain.integration import IntegrateEscalation


def test_a_conflict_names_the_phase_the_story_and_its_files():
    outcome = IntegrateEscalation("s2", ("src/app.py", "README.md"), "conflict merging m3/s2")

    payload = integrate_escalated_payload("r1", outcome, ["w1"])

    assert list(payload.items()) == [
        ("escalated", True),
        ("phase", "integrate"),
        ("story", "s2"),
        ("files", ["src/app.py", "README.md"]),
        ("detail", "conflict merging m3/s2"),
        ("run_id", "r1"),
        ("warnings", ["w1"]),
    ]


def test_a_final_verification_escalation_names_no_story_and_no_files():
    outcome = IntegrateEscalation(None, (), "the integrated branch failed its final verification")

    payload = integrate_escalated_payload("r1", outcome, [])

    assert (payload["phase"], payload["story"], payload["files"]) == ("integrate", None, [])


def test_warnings_is_the_list_given_and_there_is_no_failed_phase():
    warnings = ["w1"]

    payload = integrate_escalated_payload("r1", IntegrateEscalation("s2", (), "d", phase="merge"), warnings)

    assert (payload["warnings"] is warnings, "failed_phase" in payload, payload["phase"]) == (True, False, "merge")
