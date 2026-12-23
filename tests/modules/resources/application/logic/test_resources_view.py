"""Rule: the governor's view of the machine, from its mode, reading, slots running, ceilings, costs, gate niceness, load
and facts."""
import pytest

from tests.modules.resources.application.logic.sample_rows import CALM_LOAD, calm
from unlit.modules.resources.application.logic.resources_view import resources_view
from unlit.modules.resources.domain.host import HostFacts, HostLoad
from unlit.modules.resources.domain.limits import Ceilings, Costs, Reading

AT = 1767225731.75
"""2026-01-01T00:02:11.75Z in Unix seconds."""

CEILINGS = Ceilings(agent=4, gate=2)
COSTS = Costs(agent_mb=1024, gate_mb=2048)
FACTS = HostFacts(cores=8, ram_mb=16384, swap_mb=0)
NO_LOAD = HostLoad(None, None, None, None, None, None, None, None)
RUNNING = {"agent": 1, "gate": 2}

CALM_PRESSURE = {
    "load1": 0.1, "cpu_some10": 1.0, "mem_some10": 0.0, "mem_some60": 0.0, "mem_full10": 0.0, "io_some10": 1.0,
    "mem_available_mb": 64000, "swap_used_mb": 0,
}
NO_PRESSURE = dict.fromkeys(CALM_PRESSURE)


def view(mode: str, state: str, sampled_at: str | None, limits: dict[str, int], pressure: dict[str, object],
         gate_nice: int = 10) -> dict[str, object]:
    """The whole view of `RUNNING`, `CEILINGS`, `COSTS` and `FACTS` with the given mode, state, time, limits, pressure
    and gate niceness."""
    return {
        "mode": mode,
        "state": state,
        "sampled_at": sampled_at,
        "limits": limits,
        "running": {"agent": 1, "gate": 2},
        "ceilings": {"agent": 4, "gate": 2},
        "costs": {"agent_mb": 1024, "gate_mb": 2048},
        "gate_nice": gate_nice,
        "pressure": pressure,
        "facts": {"cores": 8, "ram_mb": 16384, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False},
    }


@pytest.mark.parametrize("given, then", [
    pytest.param({"mode": "adaptive", "reading": Reading(3, 2, "live", (), calm(7, AT)), "load": CALM_LOAD},
                 view("adaptive", "live", "2026-01-01T00:02:11Z", {"agent": 3, "gate": 2}, CALM_PRESSURE),
                 id="a live reading shows its limits and the newest sample's time"),
    pytest.param({"mode": "adaptive", "reading": Reading(2, 1, "stale", (), calm(7, AT)), "load": CALM_LOAD},
                 view("adaptive", "stale", "2026-01-01T00:02:11Z", {"agent": 2, "gate": 1}, CALM_PRESSURE),
                 id="a stale reading says so"),
    pytest.param({"mode": "adaptive", "reading": Reading(1, 1, "empty", (), None), "load": CALM_LOAD},
                 view("adaptive", "empty", None, {"agent": 1, "gate": 1}, CALM_PRESSURE),
                 id="an empty ring with a readable load shows the floor"),
    pytest.param({"mode": "adaptive", "reading": Reading(1, 1, "empty", (), None), "load": NO_LOAD},
                 view("adaptive", "empty", None, {"agent": 4, "gate": 2}, NO_PRESSURE),
                 id="an empty ring with no load reading shows the ceilings"),
    pytest.param({"mode": "adaptive", "reading": Reading(1, 1, "damaged", (), None), "load": CALM_LOAD},
                 view("adaptive", "damaged", None, {"agent": 1, "gate": 1}, CALM_PRESSURE),
                 id="a damaged ring shows its state"),
    pytest.param({"mode": "fixed", "reading": None, "load": CALM_LOAD},
                 view("fixed", "fixed", None, {"agent": 4, "gate": 2}, CALM_PRESSURE),
                 id="fixed mode shows the ceilings as the limits"),
    pytest.param({"mode": "fixed", "reading": None, "load": CALM_LOAD, "gate_nice": 15},
                 view("fixed", "fixed", None, {"agent": 4, "gate": 2}, CALM_PRESSURE, gate_nice=15),
                 id="the gate niceness is shown after the costs"),
])
def test_resources_view(given, then):
    shown = resources_view(
        given["mode"], given["reading"], RUNNING, CEILINGS, COSTS, given.get("gate_nice", 10), given["load"], FACTS)

    assert shown == then
    assert list(shown) == list(then)
