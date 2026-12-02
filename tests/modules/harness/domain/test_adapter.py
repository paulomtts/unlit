import inspect
import typing
from datetime import datetime

import pytest

from tests.modules.harness.stub_dispatch import StubDispatch
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.domain.adapter import HarnessAdapter, HarnessDispatch, LimitReporting


class StubAdapter:
    """The smallest thing that is a `HarnessAdapter`, by shape alone: it inherits from nothing."""

    name = "stub"
    capabilities = frozenset({"browser"})

    def build_command(self, d: HarnessDispatch) -> list[str]:
        return [self.name, "--model", d.model, "--result", str(d.result_path)]


def test_the_adapter_protocol_declares_exactly_three_members():
    assert typing.get_protocol_members(HarnessAdapter) == {"name", "capabilities", "build_command"}


def test_build_command_takes_a_harness_dispatch_and_returns_a_list_of_strings():
    assert list(inspect.signature(HarnessAdapter.build_command).parameters) == ["self", "d"]
    assert typing.get_type_hints(HarnessAdapter.build_command) == {"d": HarnessDispatch, "return": list[str]}


def test_a_structural_stub_satisfies_the_adapter_interface():
    adapter = StubAdapter()

    for member in typing.get_protocol_members(HarnessAdapter):
        assert hasattr(adapter, member), member
    assert StubAdapter.__bases__ == (object,)
    assert adapter.name == "stub"
    assert adapter.capabilities == frozenset({"browser"})
    argv = adapter.build_command(StubDispatch(model="opus"))
    assert argv == ["stub", "--model", "opus", "--result", "/runs/run-1/9a2524a8/implement.1/result.json"]
    assert all(type(word) is str for word in argv)


@pytest.mark.parametrize("protocol", [
    pytest.param(HarnessAdapter, id="harness-adapter"),
    pytest.param(LimitReporting, id="limit-reporting"),
    pytest.param(HarnessDispatch, id="harness-dispatch"),
])
def test_the_protocols_are_not_runtime_checkable(protocol):
    with pytest.raises(TypeError):
        isinstance(StubAdapter(), protocol)


def test_limit_reporting_and_the_dispatch_declare_exactly_their_members():
    assert typing.get_protocol_members(LimitReporting) == {"limit_hit"}
    assert list(inspect.signature(LimitReporting.limit_hit).parameters) == ["self", "text", "now"]
    assert typing.get_type_hints(LimitReporting.limit_hit) == {"text": str, "now": datetime, "return": LimitHit | None}
    assert typing.get_protocol_members(HarnessDispatch) == {"harness", "model", "cwd", "prompt_path", "result_path"}
