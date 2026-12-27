import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain.run_config import CheckConfig, HarnessAssignment

_ASSIGNMENT = {"harness": "claude", "model": "opus"}

_CHECK = {"commands": ["make check"], "max_fixes": 3, "protected": ["tests/"]}


@pytest.mark.parametrize(
    "model, payload",
    [
        pytest.param(HarnessAssignment, {**_ASSIGNMENT, "effort": "high"}, id="harness-map-entry"),
        pytest.param(CheckConfig, {**_CHECK, "retries": 1}, id="check"),
    ],
)
def test_an_unknown_key_is_refused(model, payload):
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        model.model_validate(payload)


@pytest.mark.parametrize(
    "model, payload",
    [
        pytest.param(HarnessAssignment, {"harness": "", "model": "opus"}, id="empty-harness"),
        pytest.param(CheckConfig, {"commands": []}, id="no-commands"),
        pytest.param(CheckConfig, {"commands": [""]}, id="empty-command"),
        pytest.param(CheckConfig, {"commands": ["make check"], "max_fixes": 0}, id="no-fixes"),
        pytest.param(CheckConfig, {"commands": ["make check"], "max_fixes": 6}, id="too-many-fixes"),
    ],
)
def test_a_value_out_of_bounds_is_refused(model, payload):
    with pytest.raises(ValidationError):
        model.model_validate(payload)


def test_a_check_config_is_frozen():
    check = CheckConfig(commands=["make check"])
    with pytest.raises(ValidationError, match="Instance is frozen"):
        check.max_fixes = 4
    assert (check.max_fixes, check.protected) == (2, [])


def test_a_check_config_round_trips():
    check = CheckConfig.model_validate(_CHECK)
    assert (CheckConfig.model_validate(check.model_dump(mode="json")), CheckConfig.model_validate_json(check.model_dump_json())) == (
        check,
        check,
    )
