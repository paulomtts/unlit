"""Unit: the `step_cost` payload of a step, and what a suite of commands used in all."""
import pytest

from unlit.kernel.usage import ResourceUse
from unlit.modules.workflow.application.logic.step_cost import cost_payload, suite_use

LONG = ResourceUse(10.0, 300_000, 20.0)
WIDE = ResourceUse(5.0, 500_000, 8.0)


@pytest.mark.parametrize("kind, use, payload", [
    pytest.param("agent", ResourceUse(120.0, 800_000, 600.0),
                 {"class": "agent", "wall_seconds": 600.0, "cpu_seconds": 120.0, "peak_rss_kb": 800_000},
                 id="an agent attempt"),
    pytest.param("gate", ResourceUse(1.25, 2048, 3.5),
                 {"class": "gate", "wall_seconds": 3.5, "cpu_seconds": 1.25, "peak_rss_kb": 2048},
                 id="a suite"),
])
def test_cost_payload(kind, use, payload):
    answered = cost_payload(kind, use)

    assert (answered, list(answered)) == (payload, ["class", "wall_seconds", "cpu_seconds", "peak_rss_kb"])


@pytest.mark.parametrize("uses, total", [
    pytest.param([], None, id="no command"),
    pytest.param([None, None], None, id="no command measured"),
    pytest.param([LONG], LONG, id="one use is the total"),
    pytest.param([LONG, WIDE], ResourceUse(15.0, 500_000, 28.0), id="cpu and wall summed, the larger peak"),
    pytest.param([WIDE, None, LONG], ResourceUse(15.0, 500_000, 28.0), id="a None among uses is skipped"),
])
def test_suite_use(uses, total):
    assert suite_use(uses) == total
