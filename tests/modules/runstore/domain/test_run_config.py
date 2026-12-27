import json

import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain.run_config import (
    DEFAULT_HARNESS_TIMEOUT,
    DEFAULT_MAX_CONCURRENT,
    DEFAULT_MAX_LIMIT_WAIT_HOURS,
    CheckConfig,
    HarnessAssignment,
    RunConfig,
)

_ASSIGNMENT = {"harness": "claude", "model": "opus"}

_CHECK = {"commands": ["make check"], "max_fixes": 3, "protected": ["tests/"]}

_FLOW = {
    "name": "task",
    "step": {
        "omega": {"after": "plan", "run": ["make", "docs"]},
        "beta": {"after": "plan", "run": ["make", "lint"]},
        "fmt": {"after": "review", "run": ["ruff", "format"]},
        "pack": {"after": "fmt", "run": ["uv", "build"]},
    },
}
"""A flow of four step tables written out of their names' order."""

_TWO_STEPS = {"name": "task", "step": {"pack": {"after": "review", "run": ["uv", "build"]}, "fmt": {"after": "plan", "run": ["true"]}}}

_EVERY_DEFAULT = {
    "max_concurrent_stories": 4, "dry_run": False, "launcher": "direct", "harness_map": {}, "story_id": None, "verify": [],
    "allow_no_verification": False, "isolation_warning": None, "harness_timeout": None, "harness_timeouts": {},
    "max_limit_wait_hours": 5.0, "check": None, "task_edits": None,
}

_EVERY_KEY_SET = {
    "max_concurrent_stories": 2, "dry_run": True, "launcher": "bwrap", "harness_map": {"implement": _ASSIGNMENT}, "story_id": "s-1",
    "verify": ["uv run pytest", "uv run ruff check", "uv run pytest"], "allow_no_verification": True,
    "isolation_warning": "bwrap is missing: running direct", "harness_timeout": 600.0, "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 0.5, "check": _CHECK, "task_edits": _FLOW,
}
"""A payload that sets every key to a value other than its default."""


def _dumps(config):
    return [config.model_dump(), config.model_dump(mode="json"), json.loads(config.model_dump_json())]


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"max_concurrent": 2}, id="top-level"),
        pytest.param({"harness_map": {"implement": {**_ASSIGNMENT, "effort": "high"}}}, id="harness-map-entry"),
        pytest.param({"check": {**_CHECK, "retries": 1}}, id="check"),
    ],
)
def test_an_unknown_key_is_refused(payload):
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        RunConfig.model_validate(payload)


def test_an_empty_payload_loads_every_default():
    config = RunConfig.model_validate({})
    assert {name: getattr(config, name) for name in RunConfig.model_fields} == _EVERY_DEFAULT
    assert list(RunConfig.model_fields) == list(_EVERY_DEFAULT)
    assert (DEFAULT_HARNESS_TIMEOUT, DEFAULT_MAX_LIMIT_WAIT_HOURS, DEFAULT_MAX_CONCURRENT) == (1800.0, 5.0, 4)


@pytest.mark.parametrize("field", list(_EVERY_DEFAULT))
def test_a_payload_without_a_key_loads_its_default(field):
    others = [name for name in _EVERY_DEFAULT if name != field]
    full = RunConfig.model_validate(_EVERY_KEY_SET)
    config = RunConfig.model_validate({name: _EVERY_KEY_SET[name] for name in others})
    assert getattr(config, field) == _EVERY_DEFAULT[field] != getattr(full, field)
    assert [getattr(config, name) for name in others] == [getattr(full, name) for name in others]


def test_a_config_without_a_checker_or_a_flow_dumps_without_those_keys():
    config = RunConfig()
    assert [{"check", "task_edits"} & set(dump) for dump in _dumps(config)] == [set(), set(), set()]
    assert config.model_dump(mode="json") == {key: value for key, value in _EVERY_DEFAULT.items() if key not in ("check", "task_edits")}
    loaded = RunConfig.model_validate({"check": None, "task_edits": None})
    assert (loaded.check, loaded.task_edits, loaded) == (None, None, config)


@pytest.mark.parametrize(
    "edits, order",
    [
        pytest.param(_FLOW, ["omega", "beta", "fmt", "pack"], id="four-step-tables"),
        pytest.param(_TWO_STEPS, ["pack", "fmt"], id="two-step-tables"),
    ],
)
def test_the_step_order_survives_a_dump_whose_keys_were_sorted(edits, order):
    config = RunConfig(task_edits=edits)
    stored = json.dumps(config.model_dump(mode="json"), sort_keys=True)

    loaded = RunConfig.model_validate_json(stored)

    assert list(json.loads(stored)["task_edits"]["step"]) == sorted(order) != order
    assert (loaded, list(loaded.task_edits["step"])) == (config, order)
    assert [dump["task_step_order"] for dump in _dumps(config)] == [order, order, order]


@pytest.mark.parametrize(
    "edits",
    [
        pytest.param({"name": "task", "remove": ["validate_plan"]}, id="no-step-table"),
        pytest.param({"name": "task", "step": {"pack": {"after": "review", "run": ["uv", "build"]}}}, id="one-step-table"),
    ],
)
def test_a_flow_with_fewer_than_two_step_tables_dumps_no_order(edits):
    dumps = _dumps(RunConfig(task_edits=edits))
    assert [("task_step_order" in dump, dump["task_edits"]) for dump in dumps] == [(False, edits)] * 3


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"task_step_order": ["omega", "beta", "fmt"], "task_edits": _FLOW}, id="missing-a-name"),
        pytest.param({"task_step_order": ["omega", "beta", "fmt", "pack", "zip"], "task_edits": _FLOW}, id="extra-name"),
        pytest.param({"task_step_order": ["omega", "omega", "fmt", "pack"], "task_edits": _FLOW}, id="duplicate-name"),
        pytest.param({"task_step_order": ["omega"]}, id="no-edits"),
        pytest.param({"task_step_order": "omega", "task_edits": _FLOW}, id="not-a-list"),
    ],
)
def test_a_wrong_step_order_is_refused(payload):
    with pytest.raises(ValidationError, match="task_step_order must name exactly the tables of task_edits.step"):
        RunConfig.model_validate(payload)


@pytest.mark.parametrize(
    "model, payload",
    [
        pytest.param(RunConfig, {"max_concurrent_stories": 0}, id="no-stories"),
        pytest.param(RunConfig, {"launcher": "docker"}, id="unknown-launcher"),
        pytest.param(RunConfig, {"harness_timeout": 0}, id="zero-timeout"),
        pytest.param(RunConfig, {"harness_timeout": float("inf")}, id="infinite-timeout"),
        pytest.param(RunConfig, {"harness_timeouts": {"": 60.0}}, id="empty-phase-name"),
        pytest.param(RunConfig, {"harness_timeouts": {"review": -1.0}}, id="negative-phase-timeout"),
        pytest.param(RunConfig, {"max_limit_wait_hours": -0.5}, id="negative-wait"),
        pytest.param(RunConfig, {"max_limit_wait_hours": float("nan")}, id="nan-wait"),
        pytest.param(RunConfig, {"max_limit_wait_hours": float("inf")}, id="infinite-wait"),
        pytest.param(RunConfig, {"task_edits": ["not", "an", "object"]}, id="flow-not-an-object"),
        pytest.param(HarnessAssignment, {"harness": "", "model": "opus"}, id="empty-harness"),
        pytest.param(HarnessAssignment, {"harness": "claude", "model": ""}, id="empty-model"),
        pytest.param(CheckConfig, {"commands": []}, id="no-commands"),
        pytest.param(CheckConfig, {"commands": [""]}, id="empty-command"),
        pytest.param(CheckConfig, {"commands": ["make check"], "max_fixes": 0}, id="no-fixes"),
        pytest.param(CheckConfig, {"commands": ["make check"], "max_fixes": 6}, id="too-many-fixes"),
    ],
)
def test_a_value_out_of_bounds_is_refused(model, payload):
    with pytest.raises(ValidationError):
        model.model_validate(payload)


def test_a_value_on_a_bound_is_accepted():
    config = RunConfig(max_concurrent_stories=1, max_limit_wait_hours=0.0, check={"commands": ["make check"], "max_fixes": 5})
    lowest = CheckConfig(commands=["make check"], max_fixes=1)
    assert (config.max_concurrent_stories, config.max_limit_wait_hours, config.check.max_fixes, lowest.max_fixes) == (1, 0.0, 5, 1)


def test_a_check_config_is_frozen():
    check = CheckConfig(commands=["make check"])
    with pytest.raises(ValidationError, match="Instance is frozen"):
        check.max_fixes = 4
    assert (check.max_fixes, check.protected) == (2, [])


def test_a_full_config_round_trips():
    config = RunConfig.model_validate(_EVERY_KEY_SET)
    assert (
        RunConfig.model_validate(config.model_dump(mode="json")),
        RunConfig.model_validate_json(config.model_dump_json()),
        RunConfig.model_validate(config.model_dump()),
    ) == (config, config, config)
    assert (config.harness_map["implement"], config.check, config.verify) == (
        HarnessAssignment(**_ASSIGNMENT),
        CheckConfig(**_CHECK),
        ["uv run pytest", "uv run ruff check", "uv run pytest"],
    )
