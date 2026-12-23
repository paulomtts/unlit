from types import MappingProxyType

import pytest

from unlit.modules.runs.application.logic.new_run_settings import new_run_settings
from unlit.modules.runs.domain.errors import UnknownFlowError
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.settings import ProfileValues, RecordedSettings, SettingFlags

PROFILE = ProfileValues(
    base_branch="develop",
    max_concurrent=8,
    isolation="bwrap",
    verify=("make check",),
    harness_timeout=900.0,
    harness_timeouts={"implement": 3600.0},
    specs_dir="p/specs",
    plans_dir="p/plans",
    check=CheckConfig(commands=["make lint"], max_fixes=3, protected=["tests/a.py"]),
    task_edits={"name": "task", "remove": ["validate_plan"]},
)
"""A profile that sets every value it can, each differently from the flags and the built-in defaults."""

EVERY_FLAG = SettingFlags(
    base_branch="main",
    max_concurrent=2,
    isolation="unshare",
    verify=("uv run pytest -q",),
    harness_timeout=600.0,
    harness_timeouts={"plan": 120.0},
    max_limit_wait_hours=1.5,
)
"""Every flag given."""


def values(settings: RecordedSettings, fields: str) -> tuple[object, ...]:
    return tuple(getattr(settings, field) for field in fields.split())


@pytest.mark.parametrize("flags, fields, expected", [
    pytest.param(SettingFlags(base_branch="main"), "base_branch", ("main",), id="base-branch"),
    pytest.param(SettingFlags(max_concurrent=2), "max_concurrent", (2,), id="max-concurrent"),
    pytest.param(SettingFlags(isolation="unshare"), "isolation", ("unshare",), id="isolation"),
    pytest.param(SettingFlags(verify=("uv run pytest -q",)), "verify", (("uv run pytest -q",),), id="verify"),
    pytest.param(SettingFlags(harness_timeout=600.0, harness_timeouts={"plan": 120.0}), "harness_timeout harness_timeouts",
                 (600.0, {"plan": 120.0}), id="harness-timeouts"),
    pytest.param(SettingFlags(max_limit_wait_hours=1.5), "max_limit_wait_hours", (1.5,), id="max-limit-wait"),
])
def test_each_value_comes_from_the_flag_when_given(flags, fields, expected):
    assert values(new_run_settings(flags, PROFILE), fields) == expected


@pytest.mark.parametrize("field, expected", [
    pytest.param("base_branch", "develop", id="base-branch"),
    pytest.param("max_concurrent", 8, id="max-concurrent"),
    pytest.param("isolation", "bwrap", id="isolation"),
    pytest.param("verify", ("make check",), id="verify"),
    pytest.param("harness_timeout", 900.0, id="harness-timeout"),
    pytest.param("harness_timeouts", {"implement": 3600.0}, id="harness-timeouts"),
    pytest.param("specs_dir", "p/specs", id="specs-dir"),
    pytest.param("plans_dir", "p/plans", id="plans-dir"),
    pytest.param("check", CheckConfig(commands=["make lint"], max_fixes=3, protected=["tests/a.py"]), id="check"),
])
def test_each_value_comes_from_the_profile_when_no_flag_is_given(field, expected):
    assert getattr(new_run_settings(SettingFlags(), PROFILE), field) == expected


def test_each_value_falls_to_the_built_in_default_when_neither_sets_it():
    assert new_run_settings(SettingFlags(), ProfileValues()) == RecordedSettings()


def test_no_limit_wait_flag_waits_five_hours():
    assert new_run_settings(SettingFlags(), ProfileValues()).max_limit_wait_hours == 5.0


@pytest.mark.parametrize("flags, profile, field, expected", [
    pytest.param(SettingFlags(max_concurrent=4), ProfileValues(max_concurrent=8), "max_concurrent", 4,
                 id="max-concurrent-equal-to-the-default"),
    pytest.param(SettingFlags(isolation="auto"), ProfileValues(isolation="bwrap"), "isolation", "auto",
                 id="isolation-equal-to-the-default"),
    pytest.param(SettingFlags(max_limit_wait_hours=2.5), ProfileValues(), "max_limit_wait_hours", 2.5,
                 id="limit-wait-given"),
    pytest.param(SettingFlags(max_limit_wait_hours=0.0), ProfileValues(), "max_limit_wait_hours", 0.0,
                 id="limit-wait-zero-given"),
])
def test_a_given_flag_wins_even_when_it_equals_the_default(flags, profile, field, expected):
    assert getattr(new_run_settings(flags, profile), field) == expected


@pytest.mark.parametrize("verify, profile, expected", [
    pytest.param((), PROFILE, ("make check",), id="empty-flag-falls-to-the-profile"),
    pytest.param(None, PROFILE, ("make check",), id="absent-flag-falls-to-the-profile"),
    pytest.param((), ProfileValues(verify=()), (), id="empty-flag-and-empty-profile-suite-record-none"),
])
def test_an_empty_verify_flag_falls_to_the_profile_suite(verify, profile, expected):
    assert new_run_settings(SettingFlags(verify=verify), profile).verify == expected


@pytest.mark.parametrize("flags, profile, expected", [
    pytest.param(SettingFlags(harness_timeouts={"implement": 900.0}), PROFILE, (None, {"implement": 900.0}),
                 id="flag-per-phase-only-drops-the-profile-default"),
    pytest.param(SettingFlags(harness_timeout=600.0), ProfileValues(harness_timeouts={"plan": 120.0}), (600.0, {}),
                 id="flag-default-only-drops-the-profile-map"),
    pytest.param(SettingFlags(harness_timeouts={}), PROFILE, (900.0, {"implement": 3600.0}),
                 id="an-empty-flag-map-is-not-given"),
    pytest.param(SettingFlags(), PROFILE, (900.0, {"implement": 3600.0}), id="no-timeout-flag-takes-the-profile-pair"),
    pytest.param(SettingFlags(), ProfileValues(harness_timeouts={"plan": 120.0}), (None, {"plan": 120.0}),
                 id="profile-map-only"),
    pytest.param(SettingFlags(), ProfileValues(), (None, {}), id="no-timeout-anywhere"),
])
def test_the_harness_timeouts_come_whole_from_one_source(flags, profile, expected):
    settings = new_run_settings(flags, profile)
    assert (settings.harness_timeout, settings.harness_timeouts) == expected


def test_the_recorded_per_phase_map_is_a_copy():
    per_phase = {"plan": 120.0}
    settings = new_run_settings(SettingFlags(harness_timeouts=per_phase), ProfileValues())
    per_phase["plan"] = 1.0
    per_phase["review"] = 2.0
    assert settings.harness_timeouts == {"plan": 120.0}


@pytest.mark.parametrize("flags, profile", [
    pytest.param(SettingFlags(max_concurrent=0), PROFILE, id="flag-max-concurrent-zero"),
    pytest.param(SettingFlags(max_limit_wait_hours=-1.0), PROFILE, id="flag-limit-wait-negative"),
    pytest.param(SettingFlags(harness_timeout=0.0), PROFILE, id="flag-harness-timeout-zero"),
    pytest.param(SettingFlags(), ProfileValues(max_concurrent=0), id="profile-max-concurrent-zero"),
])
def test_a_value_out_of_bounds_is_refused_whichever_source_set_it(flags, profile):
    with pytest.raises(ValueError, match="RecordedSettings"):
        new_run_settings(flags, profile)


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_new_run_takes_the_profile_checker(flags):
    assert new_run_settings(flags, PROFILE).check == CheckConfig(
        commands=["make lint"], max_fixes=3, protected=["tests/a.py"],
    )


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_silent_profile_gives_no_checker(flags):
    assert new_run_settings(flags, ProfileValues()).check is None


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_new_run_takes_the_profile_edits(flags):
    edits = new_run_settings(flags, PROFILE).task_edits

    assert (edits, type(edits)) == ({"name": "task", "remove": ["validate_plan"]}, dict)


def test_edits_given_as_a_read_only_mapping_are_recorded_as_a_dict():
    profile = ProfileValues(task_edits=MappingProxyType({"name": "task", "remove": ["validate_plan"]}))

    edits = new_run_settings(SettingFlags(), profile).task_edits

    assert (edits, type(edits)) == ({"name": "task", "remove": ["validate_plan"]}, dict)


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_silent_profile_gives_no_edits(flags):
    assert new_run_settings(flags, ProfileValues()).task_edits is None


TASK_FLOW = {"name": "task", "remove": ["validate_plan"]}
FAST_FLOW = {"name": "fast", "remove": ["spec"], "verify": False}
FLOWED = ProfileValues(task_edits=TASK_FLOW, flows={"task": TASK_FLOW, "fast": FAST_FLOW})
"""A profile whose flows `task` and `fast` both wrote a key."""

FAST_ONLY = ProfileValues(flows={"fast": FAST_FLOW})
"""A profile whose only flow that wrote a key is `fast`."""


@pytest.mark.parametrize("workflow, profile, edits", [
    pytest.param(None, FLOWED, TASK_FLOW, id="no-flag-is-the-profile-task-edits"),
    pytest.param(None, FAST_ONLY, None, id="no-flag-and-no-task-flow"),
    pytest.param("fast", FLOWED, FAST_FLOW, id="named"),
    pytest.param("fast", FAST_ONLY, FAST_FLOW, id="named-without-a-task-flow"),
    pytest.param("task", FLOWED, TASK_FLOW, id="task-written"),
    pytest.param("task", FAST_ONLY, None, id="task-not-written-is-the-bundled-task"),
    pytest.param("task", ProfileValues(), None, id="task-with-a-silent-profile"),
])
def test_the_named_flow_is_the_task_edits(workflow, profile, edits):
    assert new_run_settings(SettingFlags(workflow=workflow), profile).task_edits == edits


def test_the_named_flow_is_recorded_as_a_new_dict():
    flow = MappingProxyType({"name": "fast", "remove": ["spec"]})

    edits = new_run_settings(SettingFlags(workflow="fast"), ProfileValues(flows={"fast": flow})).task_edits

    assert (edits, type(edits)) == ({"name": "fast", "remove": ["spec"]}, dict)


@pytest.mark.parametrize("name, profile, names, message", [
    pytest.param("quick", FLOWED, ("fast", "task"), "'quick' names no flow of the profile; it has: fast, task",
                 id="sorted-names"),
    pytest.param("quick", ProfileValues(), (), "'quick' names no flow of the profile; it has: none", id="no-flows"),
    pytest.param("", FLOWED, ("fast", "task"), "'' names no flow of the profile; it has: fast, task", id="empty-name"),
])
def test_an_unknown_flow_raises_with_the_names_sorted(name, profile, names, message):
    with pytest.raises(UnknownFlowError) as caught:
        new_run_settings(SettingFlags(workflow=name), profile)

    assert (caught.value.name, caught.value.names, str(caught.value), isinstance(caught.value, ValueError)) == (
        name, names, message, True,
    )


def test_the_flow_is_chosen_before_a_settings_rule():
    with pytest.raises(UnknownFlowError):
        new_run_settings(SettingFlags(max_concurrent=0, workflow="quick"), FLOWED)
