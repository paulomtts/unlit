import math
from dataclasses import FrozenInstanceError, asdict

import pytest
from pydantic import ValidationError

from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.settings import (
    DEFAULT_ISOLATION,
    DEFAULT_MAX_CONCURRENT,
    DEFAULT_MAX_LIMIT_WAIT_HOURS,
    DEFAULT_PLANS_DIR,
    DEFAULT_SPECS_DIR,
    AgentPhases,
    ProfileValues,
    RecordedSettings,
    SettingFlags,
)

EVERY_FIELD = RecordedSettings(
    base_branch="develop",
    max_concurrent=2,
    isolation="bwrap",
    verify=("uv run pytest -q", "uv run ruff check"),
    harness_timeout=900.0,
    harness_timeouts={"implement": 3600.0, "plan": 120.5},
    specs_dir="specs",
    plans_dir="plans",
    max_limit_wait_hours=2.5,
    check=CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/architecture/test_rules.py"]),
    task_edits={"name": "task", "remove": ["validate_plan"]},
)


def test_the_built_in_defaults():
    assert (
        DEFAULT_MAX_LIMIT_WAIT_HOURS, DEFAULT_MAX_CONCURRENT, DEFAULT_ISOLATION, DEFAULT_SPECS_DIR, DEFAULT_PLANS_DIR,
    ) == (5.0, 4, "auto", "docs/superpowers/specs", "docs/superpowers/plans")


def test_an_empty_payload_loads_as_the_built_in_defaults():
    assert RecordedSettings.model_validate({}).model_dump() == {
        "base_branch": None,
        "max_concurrent": 4,
        "isolation": "auto",
        "verify": (),
        "harness_timeout": None,
        "harness_timeouts": {},
        "specs_dir": "docs/superpowers/specs",
        "plans_dir": "docs/superpowers/plans",
        "max_limit_wait_hours": 5.0,
        "check": None,
        "task_edits": None,
    }


def test_recorded_settings_wait_five_hours_by_default_and_keep_a_stored_zero():
    assert RecordedSettings().max_limit_wait_hours == 5.0
    assert RecordedSettings.model_validate({"max_limit_wait_hours": 0.0}).max_limit_wait_hours == 0.0


def test_recorded_settings_load_back_equal_from_their_stored_form():
    assert (
        RecordedSettings.model_validate(EVERY_FIELD.model_dump(mode="json")),
        RecordedSettings.model_validate_json(EVERY_FIELD.model_dump_json()),
    ) == (EVERY_FIELD, EVERY_FIELD)


@pytest.mark.parametrize("field, value", [
    pytest.param("max_concurrent", 0, id="max-concurrent-zero"),
    pytest.param("max_concurrent", -1, id="max-concurrent-negative"),
    pytest.param("max_limit_wait_hours", -1.0, id="limit-wait-negative"),
    pytest.param("max_limit_wait_hours", math.nan, id="limit-wait-nan"),
    pytest.param("max_limit_wait_hours", math.inf, id="limit-wait-inf"),
    pytest.param("harness_timeout", 0.0, id="harness-timeout-zero"),
    pytest.param("harness_timeout", math.inf, id="harness-timeout-inf"),
    pytest.param("harness_timeouts", {"implement": 0.0}, id="per-phase-timeout-zero"),
    pytest.param("harness_timeouts", {"": 60.0}, id="per-phase-empty-key"),
    pytest.param("isolation", "docker", id="isolation-outside-the-four"),
    pytest.param("specs_dir", "", id="specs-dir-empty"),
    pytest.param("plans_dir", "", id="plans-dir-empty"),
    pytest.param("base_branch", "", id="base-branch-empty"),
])
def test_a_recorded_value_out_of_bounds_is_refused(field, value):
    with pytest.raises(ValidationError):
        RecordedSettings.model_validate({field: value})


def test_an_unknown_key_is_refused():
    with pytest.raises(ValidationError):
        RecordedSettings.model_validate({"max_concurrent_stories": 4})


def test_a_payload_without_a_check_loads_with_no_checker():
    stored = EVERY_FIELD.model_dump(mode="json")
    del stored["check"]

    assert RecordedSettings.model_validate(stored).check is None


def test_a_stored_check_loads_as_a_check_config():
    loaded = RecordedSettings.model_validate({"check": {"commands": ["make check"], "protected": ["a.py"]}})

    assert loaded.check == CheckConfig(commands=["make check"], max_fixes=2, protected=["a.py"])


@pytest.mark.parametrize("check", [
    pytest.param({"commands": []}, id="no-command"),
    pytest.param({"commands": ["c"], "max_fixes": 6}, id="max-fixes-six"),
    pytest.param({"commands": ["c"], "patterns": []}, id="an-unknown-key"),
])
def test_a_recorded_check_out_of_bounds_is_refused(check):
    with pytest.raises(ValidationError):
        RecordedSettings.model_validate({"check": check})


@pytest.mark.parametrize("record, field, refusal", [
    pytest.param(EVERY_FIELD, "max_concurrent", ValidationError, id="recorded-settings"),
    pytest.param(ProfileValues(), "max_concurrent", FrozenInstanceError, id="profile-values"),
    pytest.param(SettingFlags(), "max_concurrent", FrozenInstanceError, id="setting-flags"),
])
def test_recorded_settings_are_frozen(record, field, refusal):
    with pytest.raises(refusal):
        setattr(record, field, 8)


def test_no_flag_and_a_silent_profile_are_all_none():
    assert (asdict(SettingFlags()), asdict(ProfileValues())) == (
        dict.fromkeys((
            "base_branch", "max_concurrent", "isolation", "verify", "harness_timeout", "harness_timeouts",
            "max_limit_wait_hours", "workflow",
        )),
        dict.fromkeys((
            "base_branch", "max_concurrent", "isolation", "verify", "harness_timeout", "harness_timeouts",
            "specs_dir", "plans_dir", "check", "task_edits", "flows",
        )),
    )


def test_agent_phases_keep_their_tuples_and_are_frozen():
    phases = AgentPhases(task=("plan",), milestone=("plan", "resolve"))

    with pytest.raises(FrozenInstanceError):
        phases.task = ()

    assert (phases.task, phases.milestone, phases == AgentPhases(("plan",), ("plan", "resolve"))) == (
        ("plan",), ("plan", "resolve"), True,
    )


def test_agent_phases_of_keep_the_task_and_put_the_integrate_s_names_after_it():
    assert AgentPhases.of(("plan", "implement"), ("resolve",)) == AgentPhases(
        ("plan", "implement"), ("plan", "implement", "resolve"),
    )


@pytest.mark.parametrize("task, integrate, expected", [
    pytest.param(
        ("plan", "review"), ("review", "resolve"), AgentPhases(("plan", "review"), ("plan", "review", "resolve")),
        id="in-both-lists",
    ),
    pytest.param(
        ("plan", "plan"), ("plan",), AgentPhases(("plan", "plan"), ("plan",)),
        id="twice-in-the-task",
    ),
])
def test_agent_phases_of_list_a_repeated_name_once_in_the_milestone_at_its_first_place(task, integrate, expected):
    phases = AgentPhases.of(task, integrate)

    assert (phases, phases.task, phases.milestone) == (expected, expected.task, expected.milestone)


@pytest.mark.parametrize("task, integrate, expected", [
    pytest.param((), (), AgentPhases((), ()), id="both-empty"),
    pytest.param((), ("resolve",), AgentPhases((), ("resolve",)), id="no-task-phase"),
])
def test_agent_phases_of_empty_lists(task, integrate, expected):
    assert AgentPhases.of(task, integrate) == expected


def test_a_payload_without_edits_loads_with_none():
    stored = EVERY_FIELD.model_dump(mode="json")
    del stored["task_edits"]

    assert (RecordedSettings.model_validate(stored).task_edits, RecordedSettings.model_validate({}).task_edits) == (
        None, None,
    )


def test_recorded_edits_load_back_as_given():
    stored = EVERY_FIELD.model_dump(mode="json")

    assert (stored["task_edits"], RecordedSettings.model_validate(stored).task_edits) == (
        {"name": "task", "remove": ["validate_plan"]}, {"name": "task", "remove": ["validate_plan"]},
    )


@pytest.mark.parametrize("value", [
    pytest.param(["x"], id="a-list"),
    pytest.param("x", id="a-string"),
])
def test_recorded_edits_that_are_not_an_object_are_refused(value):
    with pytest.raises(ValidationError) as raised:
        RecordedSettings.model_validate({"task_edits": value})

    assert [error["type"] for error in raised.value.errors()] == ["dict_type"]
