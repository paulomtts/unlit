import pytest

from unlit.modules.runs.application.logic.check_cap import check_cap
from unlit.modules.runs.domain.models import CheckConfig, RunConfig


@pytest.mark.parametrize("config, cap", [
    pytest.param(RunConfig(), None, id="no-checker"),
    pytest.param(RunConfig(check=CheckConfig(commands=["c"])), 2, id="the-default-cap"),
    pytest.param(RunConfig(check=CheckConfig(commands=["c"], max_fixes=1)), 1, id="the-lowest-cap"),
    pytest.param(RunConfig(check=CheckConfig(commands=["c"], max_fixes=5)), 5, id="the-highest-cap"),
])
def test_check_cap(config, cap):
    assert check_cap(config) == cap
