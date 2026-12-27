import copy

import pytest

from unlit.kernel.logic.step_order import STEP_ORDER_KEY, config_dump, step_order_restored

REFUSAL = "task_step_order must name exactly the tables of task_edits.step"

OWN_STEPS_OUT_OF_NAME_ORDER = {
    "name": "task",
    "step": {
        "zed": {"after": "implement", "run": ["true"]},
        "alpha": {"after": "implement", "run": ["true"]},
        "lint": {"after": "review", "run": ["true"]},
        "build": {"after": "lint", "run": ["true"]},
    },
}
"""A flow whose own steps are written out of their names' order."""

THE_FLOW_ORDER = ["zed", "alpha", "lint", "build"]

SORTED_STEPS = {
    "name": "task",
    "step": {
        "alpha": {"after": "implement", "run": ["true"]},
        "build": {"after": "lint", "run": ["true"]},
        "lint": {"after": "review", "run": ["true"]},
        "zed": {"after": "implement", "run": ["true"]},
    },
}
"""The same flow as a store that sorts keys gives it back."""

AN_EDITS = {"name": "task", "remove": ["validate_plan"]}

A_LOADED_PROMPT_EDITS = {
    "name": "task",
    "steps": ["plan", "changelog"],
    "step": {"changelog": {"after": "plan", "prompt": {"path": "p.md", "text": "Write the changelog.\n"}}},
}

A_CHECKER_DUMP = {"commands": ["c1", "c2"], "max_fixes": 3, "protected": ["a/"]}


def test_the_key_is_task_step_order():
    assert STEP_ORDER_KEY == "task_step_order"


@pytest.mark.parametrize("data", [
    pytest.param(None, id="none"),
    pytest.param("text", id="a-string"),
    pytest.param(["task_step_order"], id="a-list"),
    pytest.param({}, id="an-empty-mapping"),
    pytest.param({"task_edits": AN_EDITS}, id="a-mapping-without-the-order"),
])
def test_data_without_an_order_comes_back_as_given(data):
    assert step_order_restored(data) is data


def test_the_step_table_is_put_in_the_named_order():
    data = {"dry_run": True, "task_edits": SORTED_STEPS, "task_step_order": THE_FLOW_ORDER}

    result = step_order_restored(data)

    assert list(result["task_edits"]["step"]) == THE_FLOW_ORDER
    assert "task_step_order" not in result
    assert result["dry_run"] is True
    assert result["task_edits"]["name"] == "task"
    assert result["task_edits"]["step"] == OWN_STEPS_OUT_OF_NAME_ORDER["step"]
    assert all(result["task_edits"]["step"][name] == SORTED_STEPS["step"][name] for name in THE_FLOW_ORDER)


def test_the_input_is_not_mutated():
    data = {"dry_run": True, "task_edits": copy.deepcopy(SORTED_STEPS), "task_step_order": list(THE_FLOW_ORDER)}
    before = copy.deepcopy(data)

    step_order_restored(data)

    assert data == before
    assert "task_step_order" in data
    assert list(data) == ["dry_run", "task_edits", "task_step_order"]
    assert list(data["task_edits"]) == ["name", "step"]
    assert list(data["task_edits"]["step"]) == ["alpha", "build", "lint", "zed"]


@pytest.mark.parametrize("data", [
    pytest.param({"task_step_order": ["zed"], "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="missing-a-name"),
    pytest.param({"task_step_order": [*THE_FLOW_ORDER, "x"], "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="extra-name"),
    pytest.param({"task_step_order": ["zed", "zed", "alpha", "lint"], "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="a-name-twice"),
    pytest.param({"task_step_order": "zed", "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="not-a-list"),
    pytest.param({"task_step_order": ["zed"]}, id="no-edits"),
    pytest.param({"task_step_order": ["zed"], "task_edits": "x"}, id="edits-not-a-mapping"),
    pytest.param({"task_step_order": [], "task_edits": AN_EDITS}, id="no-step-table"),
    pytest.param({"task_step_order": ["zed"], "task_edits": {"step": ["zed"]}}, id="step-not-a-mapping"),
    pytest.param({"task_step_order": [1], "task_edits": {"step": {"1": {}}}}, id="a-name-not-a-string"),
    pytest.param({"task_step_order": [["zed"]], "task_edits": {"step": {"['zed']": {}}}}, id="an-unhashable-name"),
])
def test_an_order_that_does_not_name_the_step_tables_is_refused(data):
    with pytest.raises(ValueError, match=f"^{REFUSAL}$"):
        step_order_restored(data)


@pytest.mark.parametrize("check, task_edits, expected", [
    pytest.param(None, None, {"dry_run": False}, id="neither"),
    pytest.param(A_CHECKER_DUMP, None, {"dry_run": False, "check": A_CHECKER_DUMP}, id="checker-only"),
    pytest.param(None, AN_EDITS, {"dry_run": False, "task_edits": AN_EDITS}, id="edits-only"),
    pytest.param(A_CHECKER_DUMP, AN_EDITS, {"dry_run": False, "check": A_CHECKER_DUMP, "task_edits": AN_EDITS}, id="both"),
])
def test_absent_check_and_edits_leave_the_dump(check, task_edits, expected):
    dumped = {"dry_run": False, "check": check, "task_edits": task_edits}

    result = config_dump(dumped, check, task_edits)

    assert result == expected
    assert list(result) == list(expected)
    if check is not None:
        assert result["check"] is check
    if task_edits is not None:
        assert result["task_edits"] is task_edits


@pytest.mark.parametrize("task_edits, dumped_edits, expected", [
    pytest.param(OWN_STEPS_OUT_OF_NAME_ORDER, SORTED_STEPS, THE_FLOW_ORDER, id="four-tables"),
    pytest.param({"step": {"b": {}, "a": {}}}, {"step": {"a": {}, "b": {}}}, ["b", "a"], id="two-tables"),
])
def test_a_flow_with_two_step_tables_or_more_adds_the_order(task_edits, dumped_edits, expected):
    dumped = {"dry_run": False, "check": None, "task_edits": dumped_edits}

    result = config_dump(dumped, None, task_edits)

    assert result["task_step_order"] == expected
    assert result["task_edits"] is dumped_edits
    assert "check" not in result


@pytest.mark.parametrize("task_edits", [
    pytest.param(None, id="no-edits"),
    pytest.param(AN_EDITS, id="no-step-table"),
    pytest.param(A_LOADED_PROMPT_EDITS, id="one-step-table"),
    pytest.param({"step": {}}, id="empty-step-table"),
    pytest.param({"step": ["zed", "alpha"]}, id="step-not-a-mapping"),
])
def test_a_flow_with_fewer_than_two_step_tables_adds_no_order(task_edits):
    dumped = {"dry_run": False, "check": None, "task_edits": task_edits}

    result = config_dump(dumped, None, task_edits)

    assert "task_step_order" not in result


def test_a_dump_missing_an_absent_key_is_accepted():
    assert config_dump({"dry_run": False}, None, None) == {"dry_run": False}
