from types import MappingProxyType

import pytest

from unlit.modules.workflow.application.logic.check_gates import check_is_clean, hidden_paths, no_findings_gate
from unlit.modules.workflow.application.logic.findings import check_report

ROWS = [{"command": "uv run lint --json", "message": "unused import", "file": "a.py", "line": 3, "rule": None, "fix": None,
         "hint": None}]
CLEAN = check_report([], {"unlit.toml": "ab"}, "runs/x/check.1")
FOUND = check_report(ROWS, {"unlit.toml": "ab"}, "runs/x/check.1")
FOUND_DETAIL = "1 finding(s) from the check:\n- a.py:3: unused import\nAll of them: runs/x/check.1/findings.json"
NO_DETAIL = {"blocked": "check", "detail": "the check was not clean and reported no detail"}
NO_REPORT = {
    "blocked": "check",
    "detail": "the check step returned no report mapping, so nothing established that the checker found nothing",
}


@pytest.mark.parametrize("check, clean", [
    pytest.param({"clean": True}, True, id="clean true is clean"),
    pytest.param(CLEAN, True, id="a report with no findings is clean"),
    pytest.param(MappingProxyType({"clean": True}), True, id="any mapping with clean true is clean"),
    pytest.param({"clean": False}, False, id="clean false is not clean"),
    pytest.param(FOUND, False, id="a report with findings is not clean"),
    pytest.param({"clean": 1}, False, id="clean one is not clean"),
    pytest.param({"clean": "true"}, False, id="clean as text is not clean"),
    pytest.param({}, False, id="a mapping without clean is not clean"),
    pytest.param(None, False, id="none is not clean"),
    pytest.param([], False, id="a list is not clean"),
    pytest.param("clean", False, id="a string is not clean"),
])
def test_check_is_clean(check, clean):
    assert check_is_clean(check) is clean


@pytest.mark.parametrize("result, verdict", [
    pytest.param(CLEAN, None, id="a clean report passes"),
    pytest.param(FOUND, {"blocked": "check", "detail": FOUND_DETAIL}, id="a report with findings is blocked with its detail"),
    pytest.param({"clean": False, "detail": " lint found 2 "}, {"blocked": "check", "detail": " lint found 2 "},
                 id="the detail is passed through unchanged"),
    pytest.param({"clean": 1, "detail": "lint found 2"}, {"blocked": "check", "detail": "lint found 2"},
                 id="clean one is blocked"),
    pytest.param({"clean": False}, NO_DETAIL, id="no detail is blocked with the fallback"),
    pytest.param({"clean": False, "detail": ""}, NO_DETAIL, id="an empty detail is blocked with the fallback"),
    pytest.param({"clean": False, "detail": "  "}, NO_DETAIL, id="a blank detail is blocked with the fallback"),
    pytest.param({"clean": False, "detail": 3}, NO_DETAIL, id="a detail that is not text is blocked with the fallback"),
    pytest.param({"clean": "true"}, NO_DETAIL, id="clean as text is blocked with the fallback"),
    pytest.param({}, NO_DETAIL, id="a mapping without clean is blocked with the fallback"),
    pytest.param(None, NO_REPORT, id="none is blocked as no report"),
    pytest.param([], NO_REPORT, id="a list is blocked as no report"),
    pytest.param("clean", NO_REPORT, id="a string is blocked as no report"),
])
def test_no_findings_gate(result, verdict):
    assert no_findings_gate(result) == verdict


@pytest.mark.parametrize("value", [
    pytest.param({"clean": True}, id="clean true agrees"),
    pytest.param(CLEAN, id="a clean report agrees"),
    pytest.param(MappingProxyType({"clean": True}), id="a mapping proxy with clean true agrees"),
    pytest.param({"clean": False}, id="clean false agrees"),
    pytest.param(FOUND, id="a report with findings agrees"),
    pytest.param({"clean": 1}, id="clean one agrees"),
    pytest.param({"clean": "true"}, id="clean as text agrees"),
    pytest.param({}, id="a mapping without clean agrees"),
    pytest.param({"clean": False, "detail": " lint found 2 "}, id="a mapping with a detail agrees"),
    pytest.param({"clean": False, "detail": "  "}, id="a blank detail agrees"),
    pytest.param({"clean": False, "detail": 3}, id="a detail that is not text agrees"),
    pytest.param(None, id="none agrees"),
    pytest.param([], id="a list agrees"),
    pytest.param("clean", id="a string agrees"),
])
def test_the_gate_passes_exactly_when_the_check_is_clean(value):
    assert (no_findings_gate(value) is None) == check_is_clean(value)


def test_hidden_paths_names_each_entry_marked_skip_worktree_or_assume_unchanged_in_order():
    listing = "H a.py\0S unlit.toml\0h b.py\0s c.py\0M d.py\0H e f.py\0"

    assert hidden_paths(listing) == [
        "unlit.toml (skip-worktree)", "b.py (assume-unchanged)", "c.py (skip-worktree, assume-unchanged)",
    ]
    assert hidden_paths("") == []
