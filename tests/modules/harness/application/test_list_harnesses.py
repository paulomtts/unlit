"""Use case: list the harnesses that have an adapter, and the default one."""
import pytest

from tests.modules.harness.application.helpers import controller
from unlit.modules.harness.contract import Harnesses, ListHarnesses


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ListHarnesses(), Harnesses(("claude",), "claude"),
                 id="the shipped adapters sorted and the default harness"),
])
def test_list_harnesses(given, when, then):
    assert controller(**given).list_harnesses(when) == then
