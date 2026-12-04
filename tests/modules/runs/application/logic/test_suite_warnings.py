import pytest

from unlit.modules.runs.application.logic.suite_warnings import (
    kept_suite_warnings,
    replaced_suite_warning,
    with_trailing_warnings,
)


@pytest.mark.parametrize("commands, kept, warnings", [
    pytest.param(("make test",), ["uv run pytest"], ["verification: kept from checkpoint: ['uv run pytest']"],
                 id="differs"),
    pytest.param(("uv run pytest",), ["uv run pytest"], [], id="same"),
    pytest.param((), ["uv run pytest"], [], id="no-verify"),
    pytest.param(("b", "a"), ["a", "b"], ["verification: kept from checkpoint: ['a', 'b']"], id="reordered"),
    pytest.param(("a  b",), ["a b"], ["verification: kept from checkpoint: ['a b']"], id="respaced"),
    pytest.param(("x",), [], ["verification: kept from checkpoint: []"], id="opted-out-kept-empty"),
    pytest.param(("x",), None, [], id="kept-unknown"),
])
def test_kept_suite_warnings(commands, kept, warnings):
    assert kept_suite_warnings(commands, kept) == warnings


@pytest.mark.parametrize("commands, recorded, warning", [
    pytest.param(("new",), ["old"], "verification: replaced in run record: ['old']", id="differs"),
    pytest.param(("old",), ["old"], None, id="same"),
    pytest.param((), ["old"], None, id="no-verify"),
    pytest.param(("",), ["x"], "verification: replaced in run record: ['x']", id="empty-string"),
    pytest.param(("new",), [], "verification: replaced in run record: []", id="recorded-empty"),
])
def test_replaced_suite_warning(commands, recorded, warning):
    assert replaced_suite_warning(commands, recorded) == warning


@pytest.mark.parametrize("payload, warnings, answer", [
    pytest.param({"status": "done", "warnings": ["w1"]}, ("fallback", "replaced"),
                 {"status": "done", "warnings": ["w1", "fallback", "replaced"]}, id="appended-in-order"),
    pytest.param({"warnings": ["w1"]}, (None, "replaced"), {"warnings": ["w1", "replaced"]}, id="none-skipped"),
    pytest.param({"done": True}, (None, "replaced"), {"done": True, "warnings": ["replaced"]}, id="missing-key-created"),
    pytest.param({"warnings": []}, (None, None), {"warnings": []}, id="nothing-to-add"),
    pytest.param({"done": True}, (None, None), {"done": True}, id="no-key-nothing-to-add"),
    pytest.param({"warnings": ["w1"], "done": True}, ("x",), {"warnings": ["w1", "x"], "done": True},
                 id="key-kept-in-place"),
])
def test_with_trailing_warnings(payload, warnings, answer):
    result = with_trailing_warnings(payload, *warnings)

    assert (result, list(result)) == (answer, list(answer))


def test_the_payload_is_not_changed():
    payload = {"warnings": ["w1"]}

    result = with_trailing_warnings(payload, "x")

    assert (payload, result["warnings"] is payload["warnings"]) == ({"warnings": ["w1"]}, False)
