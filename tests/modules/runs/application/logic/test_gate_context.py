import pytest

from unlit.modules.runs.application.logic.gate_context import gate_context


@pytest.mark.parametrize("commands, allow, suite", [
    pytest.param(["uv run pytest"], False, ["uv run pytest"], id="one-command"),
    pytest.param(("a", "b"), True, ["a", "b"], id="a-tuple-of-two"),
    pytest.param([], False, [], id="no-commands"),
])
def test_gate_context_binds_the_four_gate_parameters(commands, allow, suite):
    result = gate_context(commands, allow)
    assert result == {
        "suite_cmds": suite,
        "allow_no_verification": allow,
        "caller_provided": False,
        "provided_verification": None,
    }
    assert list(result) == ["suite_cmds", "allow_no_verification", "caller_provided", "provided_verification"]


@pytest.mark.parametrize("allow, expected", [
    pytest.param(1, True, id="one"),
    pytest.param(0, False, id="zero"),
    pytest.param("", False, id="empty-text"),
    pytest.param("yes", True, id="some-text"),
])
def test_gate_context_reads_allow_no_verification_as_a_bool(allow, expected):
    assert gate_context(["a"], allow)["allow_no_verification"] is expected


def test_gate_context_hands_a_new_list():
    commands = ["a"]
    gate_context(commands, False)["suite_cmds"].append("b")
    assert commands == ["a"]
