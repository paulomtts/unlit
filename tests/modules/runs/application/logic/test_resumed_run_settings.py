import pytest

from unlit.modules.runs.application.logic.resumed_run_settings import resumed_run_settings
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.settings import RecordedSettings, SettingFlags

RECORDED = RecordedSettings(
    base_branch="develop",
    max_concurrent=8,
    isolation="bwrap",
    verify=("make check",),
    harness_timeout=900.0,
    harness_timeouts={"implement": 3600.0},
    specs_dir="p/specs",
    plans_dir="p/plans",
    max_limit_wait_hours=2.0,
    check=CheckConfig(commands=["make lint"], max_fixes=4, protected=["tests/a.py"]),
    task_edits={"name": "task", "remove": ["validate_plan"]},
)
"""A recorded run whose every value differs from the built-in defaults."""

EVERY_FLAG = SettingFlags(
    base_branch="main",
    max_concurrent=2,
    isolation="none",
    verify=("uv run pytest -q",),
    harness_timeout=600.0,
    harness_timeouts={"plan": 120.0},
    max_limit_wait_hours=0.0,
)
"""Every flag given."""


def test_no_flag_keeps_every_recorded_value():
    assert resumed_run_settings(RECORDED, SettingFlags()) == RECORDED


@pytest.mark.parametrize("flags, changed", [
    pytest.param(SettingFlags(base_branch="main"), {"base_branch": "main"}, id="base-branch"),
    pytest.param(SettingFlags(max_concurrent=2), {"max_concurrent": 2}, id="max-concurrent"),
    pytest.param(SettingFlags(isolation="none"), {"isolation": "none"}, id="isolation"),
    pytest.param(SettingFlags(verify=("uv run pytest -q",)), {"verify": ("uv run pytest -q",)}, id="verify"),
    pytest.param(SettingFlags(harness_timeout=600.0, harness_timeouts={"plan": 120.0}),
                 {"harness_timeout": 600.0, "harness_timeouts": {"plan": 120.0}}, id="harness-timeouts"),
    pytest.param(SettingFlags(max_limit_wait_hours=0.0), {"max_limit_wait_hours": 0.0}, id="max-limit-wait"),
])
def test_each_given_flag_replaces_its_recorded_value(flags, changed):
    assert resumed_run_settings(RECORDED, flags) == RECORDED.model_copy(update=changed)


@pytest.mark.parametrize("verify", [
    pytest.param((), id="empty"),
    pytest.param(None, id="absent"),
])
def test_an_empty_verify_flag_keeps_the_recorded_suite(verify):
    assert resumed_run_settings(RECORDED, SettingFlags(verify=verify)).verify == ("make check",)


@pytest.mark.parametrize("flags, expected", [
    pytest.param(SettingFlags(harness_timeouts={"plan": 120.0}), (None, {"plan": 120.0}),
                 id="map-only-clears-the-recorded-default"),
    pytest.param(SettingFlags(harness_timeout=600.0), (600.0, {}), id="default-only-clears-the-recorded-map"),
    pytest.param(SettingFlags(harness_timeouts={}), (900.0, {"implement": 3600.0}), id="an-empty-map-is-not-given"),
])
def test_the_harness_timeouts_are_replaced_whole_never_merged(flags, expected):
    settings = resumed_run_settings(RECORDED, flags)
    assert (settings.harness_timeout, settings.harness_timeouts) == expected


def test_the_recorded_settings_are_not_changed():
    before = RECORDED.model_dump()
    resumed_run_settings(RECORDED, SettingFlags(max_concurrent=1, verify=("x",), harness_timeouts={"plan": 60.0}))
    assert RECORDED.model_dump() == before


def test_the_resumed_per_phase_map_is_a_copy():
    per_phase = {"plan": 120.0}
    settings = resumed_run_settings(RECORDED, SettingFlags(harness_timeouts=per_phase))
    per_phase["plan"] = 1.0
    assert settings.harness_timeouts == {"plan": 120.0}


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(max_concurrent=0), id="max-concurrent-zero"),
    pytest.param(SettingFlags(max_limit_wait_hours=-1.0), id="limit-wait-negative"),
    pytest.param(SettingFlags(isolation="docker"), id="isolation-outside-the-four"),
])
def test_a_resume_flag_out_of_bounds_is_refused(flags):
    with pytest.raises(ValueError, match="RecordedSettings"):
        resumed_run_settings(RECORDED, flags)


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(SettingFlags(verify=("x",)), id="a-verify-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_resume_keeps_the_recorded_checker_whatever_the_flags(flags):
    assert resumed_run_settings(RECORDED, flags).check == CheckConfig(
        commands=["make lint"], max_fixes=4, protected=["tests/a.py"],
    )


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_run_recorded_without_a_checker_resumes_without_one(flags):
    recorded = RECORDED.model_copy(update={"check": None})

    assert resumed_run_settings(recorded, flags).check is None


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(SettingFlags(verify=("x",)), id="a-verify-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_resume_keeps_the_recorded_edits_whatever_the_flags(flags):
    assert resumed_run_settings(RECORDED, flags).task_edits == {"name": "task", "remove": ["validate_plan"]}


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_run_recorded_without_edits_resumes_without_them(flags):
    recorded = RECORDED.model_copy(update={"task_edits": None})

    assert resumed_run_settings(recorded, flags).task_edits is None
