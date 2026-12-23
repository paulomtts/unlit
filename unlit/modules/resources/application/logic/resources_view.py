from collections.abc import Mapping
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Literal

from unlit.modules.resources.domain.host import HostFacts, HostLoad
from unlit.modules.resources.domain.limits import Ceilings, Costs, Reading

SAMPLED_AT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
"""The UTC text of the newest sample's time in the view, to the whole second."""


def resources_view(
    mode: Literal["adaptive", "fixed"],
    reading: Reading | None,
    running: Mapping[str, int],
    ceilings: Ceilings,
    costs: Costs,
    gate_nice: int,
    load: HostLoad,
    facts: HostFacts,
) -> dict[str, object]:
    """The governor's view, its keys in this order: `mode`; `state` (`"fixed"` when `reading` is `None`, else
    `reading.state`); `sampled_at` (`None` when there is no `reading` or no `reading.newest`, else that sample's `at`
    in UTC as `SAMPLED_AT_FORMAT`, the fraction of a second dropped); `limits` (`{"agent", "gate"}`: the ceilings when
    `reading` is `None`, or when `reading.newest` is `None` and `load` is not readable, else the limits of `reading`);
    `running` (the `"agent"` and `"gate"` counts of `running`); `ceilings` and `costs`, each by its field names;
    `gate_nice` as given (the niceness of a verification command); `pressure` (the fields of `load`, `None` kept) and
    `facts`, each by its field names. The same arguments always give an equal dict."""
    newest = reading.newest if reading is not None else None
    return {
        "mode": mode,
        "state": "fixed" if reading is None else reading.state,
        "sampled_at": None if newest is None else datetime.fromtimestamp(newest.at, UTC).strftime(SAMPLED_AT_FORMAT),
        "limits": _limits(reading, ceilings, load),
        "running": {"agent": running["agent"], "gate": running["gate"]},
        "ceilings": asdict(ceilings),
        "costs": asdict(costs),
        "gate_nice": gate_nice,
        "pressure": asdict(load),
        "facts": asdict(facts),
    }


def _limits(reading: Reading | None, ceilings: Ceilings, load: HostLoad) -> dict[str, int]:
    if reading is None or (reading.newest is None and not load.readable):
        return asdict(ceilings)
    return {"agent": reading.agent, "gate": reading.gate}
