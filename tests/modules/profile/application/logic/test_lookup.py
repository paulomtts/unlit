import pytest

from unlit.modules.profile.application.logic.lookup import keys_named
from unlit.modules.profile.domain.published import KEYS


@pytest.mark.parametrize("name, found", [
    pytest.param("version", ["version"], id="a key finds itself"),
    pytest.param("docs", ["docs.specs", "docs.plans"], id="a table finds its keys"),
    pytest.param("check", ["check.commands", "check.max_fixes", "check.protected"], id="the check table finds its keys"),
    pytest.param("harness.timeouts.review", ["harness.timeouts.<phase>"], id="a phase finds the per-phase key"),
    pytest.param("harness.timeouts.reviw", [], id="a misspelled phase finds nothing"),
])
def test_keys_named(name, found):
    assert [k.name for k in keys_named(KEYS, name)] == found
