"""Unit: an attempt that ran at least `NEAR_LIMIT_SHARE` of its timeout gets the near-limit warning."""
import pytest

from unlit.modules.workflow.application.logic.near_limit import NEAR_LIMIT_SHARE, near_limit_warning


@pytest.mark.parametrize("phase, n, duration, timeout, expected", [
    pytest.param("spec", 1, 1440.0, 1800.0, "phase 'spec': attempt 1 ran 24.0 of 30.0 min (80% of its limit)",
                 id="80 percent flags"),
    pytest.param("spec", 1, 1439.0, 1800.0, None, id="just under does not"),
    pytest.param("task", 2, 1800.0, 1800.0, "phase 'task': attempt 2 ran 30.0 of 30.0 min (100% of its limit)",
                 id="the whole limit flags at 100"),
    pytest.param("plan", 1, 1900.0, 1800.0, "phase 'plan': attempt 1 ran 31.7 of 30.0 min (106% of its limit)",
                 id="past the limit flags above 100"),
])
def test_near_limit_warning(phase, n, duration, timeout, expected):
    assert near_limit_warning(phase, n, duration, timeout) == expected


def test_the_share_is_eighty_percent():
    assert NEAR_LIMIT_SHARE == 0.8
