from datetime import timedelta

import pytest

from unlit.modules.workflow.application.logic.agent_timeout import AGENT_TIMEOUT_FLOOR, LAUNCHER_TIMEOUT, agent_timeout
from unlit.modules.workflow.domain.dispatch import DEFAULT_TIMEOUT
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN


def test_the_launcher_timeout_is_thirty_minutes():
    assert LAUNCHER_TIMEOUT == timedelta(minutes=30)


def test_the_launcher_timeout_is_dispatchs_default_timeout():
    assert LAUNCHER_TIMEOUT == timedelta(seconds=DEFAULT_TIMEOUT)


def test_the_floor_is_the_launcher_timeout_plus_the_one_margin():
    assert LAUNCHER_MARGIN == timedelta(minutes=5)
    assert AGENT_TIMEOUT_FLOOR == LAUNCHER_TIMEOUT + LAUNCHER_MARGIN
    assert AGENT_TIMEOUT_FLOOR == timedelta(seconds=2100)


@pytest.mark.parametrize("minutes, timeout", [
    pytest.param(20, AGENT_TIMEOUT_FLOOR, id="twenty minutes is raised to the floor"),
    pytest.param(35, AGENT_TIMEOUT_FLOOR, id="thirty-five minutes is the floor itself"),
    pytest.param(36, timedelta(minutes=36), id="thirty-six minutes is above the floor and kept"),
    pytest.param(90, timedelta(minutes=90), id="ninety minutes is kept"),
])
def test_agent_timeout(minutes, timeout):
    assert agent_timeout(minutes) == timeout
