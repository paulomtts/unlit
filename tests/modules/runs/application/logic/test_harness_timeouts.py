import pytest

from unlit.modules.runs.application.logic.harness_timeouts import (
    HARNESS_TIMEOUT_MAX,
    HARNESS_TIMEOUT_MIN,
    TIMEOUT_OPTION,
    parse_harness_timeouts,
)
from unlit.modules.runs.domain.errors import RunFlagError

TASK = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
MILESTONE = (*TASK, "resolve")
TASK_TEXT = ", ".join(TASK)


def parsed(*values: str, phases: tuple[str, ...] = TASK) -> tuple[float | None, dict[str, float]]:
    return parse_harness_timeouts(values, phases=phases)


def test_the_bounds_and_the_option():
    assert (HARNESS_TIMEOUT_MIN, HARNESS_TIMEOUT_MAX, TIMEOUT_OPTION) == (60, 86400, "'--harness-timeout'")


def test_no_value_gives_no_default_and_no_phase():
    assert parsed() == (None, {})


@pytest.mark.parametrize("value, seconds", [
    pytest.param("600", 600.0, id="whole"),
    pytest.param("600.5", 600.5, id="fraction"),
    pytest.param("1e3", 1000.0, id="exponent"),
])
def test_a_bare_value_is_the_run_default(value, seconds):
    assert parsed(value) == (seconds, {})


def test_a_phase_value_sets_that_phase():
    assert parsed("spec=600") == (None, {"spec": 600.0})


def test_bare_and_phase_values_mix():
    assert parsed("spec=600", "900", "implement=3600") == (900.0, {"spec": 600.0, "implement": 3600.0})


def test_the_order_does_not_matter():
    assert (parsed("spec=600", "900"), parsed("900", "spec=600")) == ((900.0, {"spec": 600.0}), (900.0, {"spec": 600.0}))


@pytest.mark.parametrize("value", [
    pytest.param("60", id="lowest"),
    pytest.param("60.0", id="lowest-as-float"),
    pytest.param("86400", id="highest"),
])
def test_the_bounds_are_accepted(value):
    assert (parsed(value), parsed(f"review={value}")) == ((float(value), {}), (None, {"review": float(value)}))


def test_resolve_is_accepted_only_with_the_milestone_phases():
    assert parsed("resolve=600", phases=MILESTONE) == (None, {"resolve": 600.0})


@pytest.mark.parametrize("values, message", [
    pytest.param(("",), "'' has an empty value; expected [PHASE=]SECONDS", id="empty"),
    pytest.param(("spec=",), "'spec=' has an empty value; expected [PHASE=]SECONDS", id="empty-phase-value"),
    pytest.param(("abc",), "'abc': 'abc' is not a number of seconds", id="not-a-number"),
    pytest.param(("spec=abc",), "'spec=abc': 'abc' is not a number of seconds", id="phase-not-a-number"),
    pytest.param(("spec=600=1",), "'spec=600=1': '600=1' is not a number of seconds", id="split-on-the-first-equals"),
    pytest.param(("nan",), "'nan': 'nan' is not a finite number of seconds", id="nan"),
    pytest.param(("inf",), "'inf': 'inf' is not a finite number of seconds", id="inf"),
    pytest.param(("-inf",), "'-inf': '-inf' is not a finite number of seconds", id="minus-inf"),
    pytest.param(("spec=nan",), "'spec=nan': 'nan' is not a finite number of seconds", id="phase-nan"),
    pytest.param(("59",), "'59': seconds must be from 60 to 86400 inclusive", id="below"),
    pytest.param(("59.9",), "'59.9': seconds must be from 60 to 86400 inclusive", id="just-below"),
    pytest.param(("86401",), "'86401': seconds must be from 60 to 86400 inclusive", id="above"),
    pytest.param(("0",), "'0': seconds must be from 60 to 86400 inclusive", id="zero"),
    pytest.param(("-5",), "'-5': seconds must be from 60 to 86400 inclusive", id="negative"),
    pytest.param(("spec=59",), "'spec=59': seconds must be from 60 to 86400 inclusive", id="phase-below"),
    pytest.param(("=600",), "'=600' has an empty phase name; expected PHASE=SECONDS", id="empty-phase-name"),
    pytest.param(("bogus=600",), f"'bogus=600': unknown phase 'bogus'; the agent phases are: {TASK_TEXT}",
                 id="unknown-phase"),
    pytest.param(("Spec=600",), f"'Spec=600': unknown phase 'Spec'; the agent phases are: {TASK_TEXT}",
                 id="matched-exactly"),
    pytest.param((" spec=600",), f"' spec=600': unknown phase ' spec'; the agent phases are: {TASK_TEXT}",
                 id="not-stripped"),
    pytest.param(("resolve=600",), f"'resolve=600': unknown phase 'resolve'; the agent phases are: {TASK_TEXT}",
                 id="resolve-is-no-task-phase"),
    pytest.param(("bogus=abc",), f"'bogus=abc': unknown phase 'bogus'; the agent phases are: {TASK_TEXT}",
                 id="phase-checked-before-seconds"),
    pytest.param(("600", "600"), "the run default is given twice; give one bare SECONDS", id="default-twice"),
    pytest.param(("600", "900"), "the run default is given twice; give one bare SECONDS", id="default-twice-differing"),
    pytest.param(("spec=600", "spec=900"), "phase 'spec' is given twice", id="phase-twice"),
    pytest.param(("59", "bogus=600"), "'59': seconds must be from 60 to 86400 inclusive", id="the-first-bad-value-decides"),
])
def test_each_bad_value_is_refused_naming_the_option(values, message):
    with pytest.raises(RunFlagError) as caught:
        parsed(*values)

    assert (caught.value.option, caught.value.message) == ("'--harness-timeout'", message)


def test_an_unknown_phase_lists_the_milestone_phases_in_declared_order():
    with pytest.raises(RunFlagError) as caught:
        parsed("bogus=600", phases=MILESTONE)

    assert caught.value.message == f"'bogus=600': unknown phase 'bogus'; the agent phases are: {TASK_TEXT}, resolve"
